"""No orphans: every route has a caller in the page, and every call the page makes has a route.

The page reaches the backend only through frontend/src/api.ts (call and link) and the health check's own fetch.
Each entry of the api object is also used by a screen, so a call that nothing on the page makes is caught too.
"""
import re
from pathlib import Path

from fastapi.routing import APIRoute

from app.api import router

FRONTEND = Path(__file__).resolve().parents[2] / "frontend" / "src"
CALL = re.compile(r"""\b(?:call(?:<[^(]*>)?|link)\(\s*'(GET|POST|PUT|PATCH|DELETE)'\s*,\s*[`'](/api/[^`'?$]*(?:\$\{[^}]*\}[^`'?$]*)*)""")
FETCH = re.compile(r"""\bfetch\(\s*'(/api/[^']*)'""")
ENTRY = re.compile(r"^  (\w+): ", re.M)


def page_calls() -> set[tuple[str, str]]:
    found = set()
    for path in FRONTEND.rglob("*"):
        if path.suffix not in {".ts", ".vue"} or "__tests__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        for method, address in CALL.findall(text):
            found.add((method, re.sub(r"\$\{[^}]*\}", "{param}", address)))
        for address in FETCH.findall(text):
            found.add(("GET", address))
    return found


def routes() -> set[tuple[str, str]]:
    found = set()
    for route in router.routes:
        if isinstance(route, APIRoute):
            for method in route.methods:
                found.add((method, re.sub(r"\{[^}]*\}", "{param}", route.path)))
    return found


def test_the_scan_finds_the_page_calls() -> None:
    # Guards the scan itself: if the pattern stopped matching, both sets below would shrink together.
    assert ("POST", "/api/calculate") in page_calls()
    assert ("GET", "/api/results/{param}/export/{param}") in page_calls()
    assert ("GET", "/api/health") in page_calls()


def test_every_route_has_a_caller_and_every_call_has_a_route() -> None:
    calls, served = page_calls(), routes()
    assert sorted(served - calls) == [], "routes nothing on the page calls"
    assert sorted(calls - served) == [], "calls the page makes that no route serves"


def test_every_api_entry_is_used_by_the_page() -> None:
    api_text = (FRONTEND / "api.ts").read_text(encoding="utf-8")
    block = api_text[api_text.index("export const api = {"):]
    entries = ENTRY.findall(block)
    assert len(entries) >= 15
    others = "\n".join(p.read_text(encoding="utf-8") for p in FRONTEND.rglob("*")
                       if p.suffix in {".ts", ".vue"} and p.name != "api.ts" and "__tests__" not in p.parts)
    unused = [name for name in entries if not re.search(rf"\bapi\.{name}\(", others)]
    assert unused == []
