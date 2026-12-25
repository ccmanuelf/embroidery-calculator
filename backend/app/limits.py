"""What keeps one visitor of the public demo from taking it down for everyone (security audit, Dec 25).

The demo is one small free web service, with little memory and CPU, open to anyone. On the demo only:
- a request that calculates, reads a logo's file or picture, or exports is counted per client, 60 a minute, and a
  preview on a budget of its own, 300 a minute (RateLimiter), each refused past that with 429;
- reading a picture or a design file, and a PDF or XLSX export, run at most two at a time (heavy_slot): a request
  waits for its place on the event loop, its body still unread and holding no worker thread;
- a picture over DEMO_MAX_PIXELS is refused from its header (app.picture), and the saved runs are capped
  (prune_demo_store).
Everywhere: a request body is counted as it arrives (BodyLimit), so a body sent without a length is held to the same
limit as one that states it. None of this touches a figure: a request is answered as before, or refused.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

import anyio
from fastapi import HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db import LastInputs, Result, now

# The demo's limits. Each visitor keeps their newest DEMO_RUNS_PER_VISITOR saved runs; the demo keeps at most
# DEMO_RUNS_TOTAL saved runs and DEMO_LAST_INPUTS_TOTAL visitors' last inputs in all, the oldest going first.
DEMO_RUNS_PER_VISITOR = 50
DEMO_RUNS_TOTAL = 5000
DEMO_LAST_INPUTS_TOTAL = 5000
DEMO_REQUESTS_PER_MINUTE = 60
DEMO_PREVIEWS_PER_MINUTE = 300
DEMO_HEAVY_AT_ONCE = 2

# Two heavy jobs at a time on the demo; the rest wait their turn. A threading semaphore, so one place is shared by
# every event loop and freed by the worker thread that ran the job.
HEAVY = threading.BoundedSemaphore(DEMO_HEAVY_AT_ONCE)
HEAVY_POLL_S = 0.02

# Why a client is refused: past its own requests a minute, or a new client while the rate table is full.
TOO_MANY = "too_many_requests"
BUSY = "demo_busy"


@asynccontextmanager
async def heavy_slot(demo: bool) -> AsyncIterator[Callable]:
    """Yields run(work, *args), which runs work in a worker thread. On the demo the block is entered only once one of
    HEAVY's places is free: the request waits on the event loop (no worker thread, its body not read yet). The place
    is freed by the thread when the work ends, or on leaving the block if no work started, so a request cancelled
    while its work still runs never lets a third job in beside it."""
    if not demo:
        yield run_in_threadpool
        return
    while not HEAVY.acquire(blocking=False):
        await anyio.sleep(HEAVY_POLL_S)
    started = [False]

    def owned(work: Callable, *args):
        started[0] = True
        try:
            return work(*args)
        finally:
            HEAVY.release()

    async def run(work: Callable, *args):
        return await run_in_threadpool(owned, work, *args)

    try:
        yield run
    finally:
        if not started[0]:
            HEAVY.release()


def client_key(request: Request) -> str:
    """Who is asking, for the rate limit: the last address in X-Forwarded-For, which the host's own proxy appends
    (any address before it is the client's own word), or else the address the request came from."""
    forwarded = request.headers.get("x-forwarded-for", "")
    last = forwarded.split(",")[-1].strip()
    if last:
        return last
    return request.client.host if request.client else ""


class RateLimiter:
    """At most `limit` requests per client in any `window_s` seconds. A client with no request in the last window is
    dropped from the table, and the table never holds more than `max_keys` clients: past that, a new client is
    refused until an idle one is dropped."""

    def __init__(self, limit: int = DEMO_REQUESTS_PER_MINUTE, window_s: float = 60, max_keys: int = 10_000,
                 clock: Callable[[], float] = time.monotonic):
        self.limit, self.window, self.max_keys, self.clock = limit, window_s, max_keys, clock
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()
        self._next_prune = 0.0

    def __len__(self) -> int:
        return len(self._hits)

    def _prune(self, cutoff: float) -> None:
        for key in [k for k, hits in self._hits.items() if not hits or hits[-1] <= cutoff]:
            del self._hits[key]

    def allow(self, key: str) -> bool:
        return self.check(key) is None

    def check(self, key: str) -> str | None:
        """Counts the request and answers None, or why it is refused (TOO_MANY or BUSY) without counting it."""
        with self._lock:
            stamp = self.clock()
            cutoff = stamp - self.window
            if stamp >= self._next_prune or len(self._hits) >= self.max_keys:
                self._prune(cutoff)
                self._next_prune = stamp + self.window
            hits = self._hits.get(key)
            if hits is None:
                if len(self._hits) >= self.max_keys:
                    return BUSY
                hits = self._hits[key] = deque()
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if len(hits) >= self.limit:
                return TOO_MANY
            hits.append(stamp)
            return None


def _held_to(request: Request, limiter: RateLimiter) -> None:
    if not getattr(request.app.state, "demo", False):
        return
    refusal = limiter.check(client_key(request))
    if refusal is None:
        return
    detail = {"error": BUSY} if refusal == BUSY else {"error": TOO_MANY, "params": {"per_minute": limiter.limit}}
    raise HTTPException(429, detail=detail, headers={"Retry-After": str(int(limiter.window))})


def rate_limited(request: Request) -> None:
    """A route's dependency: on the demo, refuses a client past its requests a minute with 429."""
    _held_to(request, request.app.state.rate_limiter)


def preview_rate_limited(request: Request) -> None:
    """The live preview's dependency: the same, on a budget of its own, so typing quickly never uses up saving's."""
    _held_to(request, request.app.state.preview_limiter)


def prune_demo_store(db: Session, visitor: str) -> None:
    """After a demo run is saved: the visitor keeps their newest DEMO_RUNS_PER_VISITOR runs, the demo its newest
    DEMO_RUNS_TOTAL runs and DEMO_LAST_INPUTS_TOTAL last inputs; older ones are deleted. Only demo rows (a run with a
    visitor, last inputs under a visitor's key) are ever deleted. Outside the demo a saved result is never deleted
    (app.db, Result): this runs on the demo only, as one statement on the table, not through the add-only model."""
    results = Result.__table__
    keep_own = select(Result.id).where(Result.visitor == visitor).order_by(Result.id.desc()).offset(
        DEMO_RUNS_PER_VISITOR)
    keep_all = select(Result.id).where(Result.visitor.is_not(None)).order_by(Result.id.desc()).offset(
        DEMO_RUNS_TOTAL)
    for older in (keep_own, keep_all):
        ids = list(db.scalars(older))
        if ids:
            db.execute(delete(results).where(results.c.id.in_(ids)))
    demo_rows = LastInputs.username.like("visitor:%")
    over = (db.scalar(select(func.count()).select_from(LastInputs).where(demo_rows)) or 0) - DEMO_LAST_INPUTS_TOTAL
    if over > 0:
        oldest = list(db.scalars(select(LastInputs.username).where(demo_rows)
                                 .order_by(LastInputs.saved_at.is_not(None), LastInputs.saved_at).limit(over)))
        db.execute(delete(LastInputs.__table__).where(LastInputs.__table__.c.username.in_(oldest)))


def touch(last: LastInputs) -> None:
    last.saved_at = now()


class BodyLimit:
    """Counts each /api request's body as it arrives and refuses it with 413 past its limit, whether or not the
    request stated a length (a stated length past the limit is refused earlier, in app.main). `limit_for(path)` gives
    the limit and the refusal's detail for a path."""

    def __init__(self, app, limit_for: Callable[[str], tuple[int, dict]]):
        self.app, self.limit_for = app, limit_for

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            return await self.app(scope, receive, send)
        limit, detail = self.limit_for(scope["path"])
        seen = 0

        async def counted():
            nonlocal seen
            message = await receive()
            if message["type"] == "http.request":
                seen += len(message.get("body", b""))
                if seen > limit:
                    raise HTTPException(413, detail=detail)
            return message

        return await self.app(scope, counted, send)
