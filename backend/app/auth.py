"""Solo and team modes, accounts, sign-in and roles (conventions note, section 3).

Solo: no sign-in; whoever opens the page is the one Admin.
Team: sign-in with a name and password; four roles.
Public demo (EMBROIDERY_DEMO=1): solo for every visitor, each browser its own anonymous PowerUser, no accounts.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import threading
import time
from datetime import timedelta
from urllib.parse import urlsplit

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import AppState, SessionToken, User, now

ROLES = ("reader", "creator", "poweruser", "admin")
RANK = {role: i for i, role in enumerate(ROLES)}
COOKIE = "emb_session"
SESSION_HOURS = 12
MIN_PASSWORD = 10
SOLO_USER = "solo"
# The public demo's anonymous visitor: a random id in this cookie, never shown on screen or in an export.
VISITOR_COOKIE = "emb_visitor"
_VISITOR_ID = re.compile(r"[A-Za-z0-9_-]{22,43}")

_SCRYPT = {"n": 2**14, "r": 8, "p": 1, "dklen": 32}


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT)
    return f"scrypt${salt.hex()}${digest.hex()}"


def check_password(password: str, stored: str) -> bool:
    try:
        _, salt_hex, digest_hex = stored.split("$")
    except ValueError:
        return False
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), **_SCRYPT)
    return hmac.compare_digest(digest.hex(), digest_hex)


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(db: Session, user: User) -> str:
    # Expired rows are cleared on each sign-in, so they don't pile up.
    for old in db.scalars(select(SessionToken).where(SessionToken.expires_at < now())):
        db.delete(old)
    token = secrets.token_urlsafe(32)
    db.add(SessionToken(token_hash=_token_hash(token), user_id=user.id,
                        expires_at=now() + timedelta(hours=SESSION_HOURS)))
    db.commit()
    return token


def end_session(db: Session, token: str | None) -> None:
    if token:
        row = db.get(SessionToken, _token_hash(token))
        if row:
            db.delete(row)
            db.commit()


def end_all_sessions(db: Session, user_id: int | None = None) -> None:
    query = select(SessionToken)
    if user_id is not None:
        query = query.where(SessionToken.user_id == user_id)
    for row in db.scalars(query):
        db.delete(row)
    db.commit()


# Checked when the name is unknown, so a wrong name takes as long as a wrong password.
_DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


class SignInLimiter:
    """Five tries per name and address, and 30 per address across all names, in 15 minutes.

    A try is counted before the password is checked, so parallel requests can't slip past the limit;
    a right password gives the try back.
    """

    def __init__(self, limit: int = 5, address_limit: int = 30, window_s: float = 900, max_keys: int = 10_000):
        self.limit, self.address_limit, self.window, self.max_keys = limit, address_limit, window_s, max_keys
        self._tries: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def _prune(self) -> None:
        cutoff = time.monotonic() - self.window
        for key in list(self._tries):
            kept = [t for t in self._tries[key] if t > cutoff]
            if kept:
                self._tries[key] = kept
            else:
                del self._tries[key]

    def reserve(self, name: str, address: str) -> bool:
        """Count one try. False when the name or the address is over its limit."""
        with self._lock:
            self._prune()
            pair, addr = f"{name}|{address}", f"|{address}"
            if len(self._tries.get(pair, [])) >= self.limit or len(self._tries.get(addr, [])) >= self.address_limit:
                return False
            if len(self._tries) >= self.max_keys:
                return False
            stamp = time.monotonic()
            self._tries.setdefault(pair, []).append(stamp)
            self._tries.setdefault(addr, []).append(stamp)
            return True

    def cleared(self, name: str, address: str) -> None:
        with self._lock:
            self._tries.pop(f"{name}|{address}", None)
            tries = self._tries.get(f"|{address}")
            if tries:
                tries.pop()


class Caller:
    def __init__(self, username: str, role: str, user_id: int | None = None, visitor: str | None = None):
        self.username, self.role, self.user_id, self.visitor = username, role, user_id, visitor

    @property
    def owner(self) -> str:
        """Whose last inputs these are: the account's name, or on the public demo this visitor's own key."""
        return f"visitor:{self.visitor}" if self.visitor else self.username

    def at_least(self, role: str) -> bool:
        return RANK[self.role] >= RANK[role]

    @property
    def sees_costs(self) -> bool:
        return self.at_least("poweruser")


def get_db(request: Request):
    with request.app.state.sessionmaker() as db:
        yield db


def mode(db: Session) -> str:
    return db.get(AppState, 1).mode


def host_name(netloc: str | None) -> str | None:
    if not netloc:
        return None
    try:
        return urlsplit(f"//{netloc}").hostname
    except ValueError:
        return None


LOOPBACK_ADDRESSES = ("127.0.0.1", "::1")
LOOPBACK_NAMES = ("127.0.0.1", "localhost", "::1")
# Headers a proxy in front of the app adds; the page's own calls (frontend/src/api.ts) set none of them. A request
# that carries one came through a proxy, whose address and host names the request's own words could have set.
FORWARDED_HEADERS = ("x-forwarded-for", "x-forwarded-proto", "x-forwarded-host", "forwarded")


def from_this_computer(request: Request) -> bool:
    """Solo mode trusts whoever opens the page, so it only answers the computer it runs on. A request that came
    through a proxy is never taken as this computer's (security audit, Dec 25), whatever address it names."""
    if any(name in request.headers for name in FORWARDED_HEADERS):
        return False
    address = request.client.host if request.client else ""
    return address in LOOPBACK_ADDRESSES and host_name(request.headers.get("host")) in LOOPBACK_NAMES


def on_demo(request: Request) -> bool:
    return bool(getattr(request.app.state, "demo", False))


def cookie_is_secure(request: Request) -> bool:
    """Every cookie the app sets is Secure on the public demo (served over HTTPS, whatever the proxy says), when
    EMBROIDERY_COOKIE_SECURE=1, or when the request came over HTTPS."""
    return on_demo(request) or bool(request.app.state.cookie_secure) or request.url.scheme == "https"


def visitor_id(cookie: str | None) -> tuple[str, bool]:
    """The visitor's id from its cookie, or a new random one (True when new)."""
    if cookie and _VISITOR_ID.fullmatch(cookie):
        return cookie, False
    return secrets.token_urlsafe(24), True


def not_on_demo(code: str):
    """Refuses a route on the public demo: nobody can lock the app or change what every visitor shares."""
    def check(request: Request) -> None:
        if on_demo(request):
            raise HTTPException(403, detail={"error": code})

    return check


def current_caller(request: Request, db: Session = Depends(get_db)) -> Caller:
    if on_demo(request):
        # Solo for every visitor, whatever mode the store holds; each browser is its own PowerUser.
        return Caller(SOLO_USER, "poweruser", visitor=request.state.visitor)
    if mode(db) == "solo":
        if not from_this_computer(request):
            raise HTTPException(403, detail={"error": "solo_this_computer"})
        return Caller(SOLO_USER, "admin")
    token = request.cookies.get(COOKIE)
    if not token:
        raise HTTPException(401, detail={"error": "sign_in_needed"})
    row = db.get(SessionToken, _token_hash(token))
    if row is None:
        raise HTTPException(401, detail={"error": "sign_in_needed"})
    expires = row.expires_at if row.expires_at.tzinfo else row.expires_at.replace(tzinfo=now().tzinfo)
    if expires < now():
        db.delete(row)
        db.commit()
        raise HTTPException(401, detail={"error": "sign_in_needed"})
    user = db.get(User, row.user_id)
    if user is None or not user.active:
        raise HTTPException(401, detail={"error": "sign_in_needed"})
    return Caller(user.username, user.role, user.id)


def require(role: str):
    def check(caller: Caller = Depends(current_caller)) -> Caller:
        if not caller.at_least(role):
            raise HTTPException(403, detail={"error": "role_needed", "role": role})
        return caller

    return check
