"""The backend: the API, one SQLite file, and the built frontend served as static files."""

import os
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app import designfile, limits, picture
from app.api import router
from app.auth import VISITOR_COOKIE, SignInLimiter, cookie_is_secure, host_name, visitor_id
from app.db import make_sessionmaker

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "font-src 'self' data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; "
        "base-uri 'none'; form-action 'self'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin",
}
UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}
MAX_BODY_BYTES = 1_000_000
LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1")


def allowed_hosts() -> set[str]:
    """Host names the app answers to. Loopback by default; a team install adds its own name."""
    extra = os.environ.get("EMBROIDERY_ALLOWED_HOSTS", "")
    return set(LOOPBACK_HOSTS) | {h.strip().lower() for h in extra.split(",") if h.strip()}


def cookie_secure() -> bool:
    """Set EMBROIDERY_COOKIE_SECURE=1 when the page is served over HTTPS (for example behind a proxy)."""
    return os.environ.get("EMBROIDERY_COOKIE_SECURE", "") == "1"


def demo_on() -> bool:
    """Set EMBROIDERY_DEMO=1 for the public demo: every visitor solo, each browser its own PowerUser, nothing shared
    saved, no accounts (SPEC, Public demo)."""
    return os.environ.get("EMBROIDERY_DEMO", "") == "1"


def body_limit(path: str) -> tuple[int, dict]:
    """A request body's limit and the refusal past it: a logo's picture may be larger than any other request, and a
    design file or picture too big says so in the words of the file, not of a request."""
    if path == "/api/picture":
        return picture.MAX_BYTES, picture.too_large()
    if path == "/api/design-file":
        return designfile.MAX_BYTES, designfile.too_large()
    return MAX_BODY_BYTES, {"error": "too_large"}


def create_app(frontend_dist: Path = FRONTEND_DIST, db_url: str | None = None) -> FastAPI:
    # No /docs, /redoc or /openapi.json: nothing in the page calls them (no orphans).
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.sessionmaker = make_sessionmaker(db_url)
    app.state.limiter = SignInLimiter()
    app.state.allowed_hosts = allowed_hosts()
    app.state.cookie_secure = cookie_secure()
    app.state.demo = demo_on()
    app.state.rate_limiter = limits.RateLimiter()
    app.state.preview_limiter = limits.RateLimiter(limit=limits.DEMO_PREVIEWS_PER_MINUTE)
    # Added before the guard below, so it runs inside it: a body sent without a length is counted as it arrives.
    app.add_middleware(limits.BodyLimit, limit_for=body_limit)

    @app.middleware("http")
    async def guard(request: Request, call_next):
        # Only known host names: a site that points its own name at this computer (DNS rebinding)
        # is refused before its Origin could ever match.
        host = request.headers.get("host")
        if host_name(host) not in app.state.allowed_hosts:
            return JSONResponse({"detail": {"error": "wrong_host"}}, status_code=400)
        new_visitor = False
        if app.state.demo:
            request.state.visitor, new_visitor = visitor_id(request.cookies.get(VISITOR_COOKIE))
        # A page on another site cannot make the browser change anything here: a changing request
        # that names an origin must name this one.
        if request.method in UNSAFE and request.url.path.startswith("/api/"):
            origin = request.headers.get("origin")
            if origin and urlsplit(origin).netloc != host:
                return JSONResponse({"detail": {"error": "wrong_origin"}}, status_code=403)
            length = request.headers.get("content-length")
            limit, detail = body_limit(request.url.path)
            if length and (not length.isdigit() or int(length) > limit):
                return JSONResponse({"detail": detail}, status_code=413)
        response = await call_next(request)
        if new_visitor:
            # HttpOnly, so no script reads it; Lax, so following a link to the demo keeps the visitor's own runs.
            response.set_cookie(VISITOR_COOKIE, request.state.visitor, httponly=True, samesite="lax",
                                secure=cookie_is_secure(request), path="/")
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        # The demo's host serves it over HTTPS (README › Public demo), so it says so on every answer, whatever the proxy
        # sends.
        if app.state.cookie_secure or app.state.demo:
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    @app.exception_handler(RequestValidationError)
    async def bad_request(request: Request, exc: RequestValidationError):
        first = exc.errors()[0] if exc.errors() else {}
        where = ".".join(str(p) for p in first.get("loc", ())[1:]) or "body"
        return JSONResponse({"detail": {"error": "bad_request", "field": where, "params": {}}}, status_code=422)

    app.include_router(router)

    # Mounted last, so it can't shadow a route. A missing folder stops the server at startup: build the frontend first.
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
    return app
