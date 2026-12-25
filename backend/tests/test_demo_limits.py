"""The public demo's limits (security audit, Dec 25, the owner's "Audit first"), through the real app: one visitor
cannot fill the demo's disk, use up its memory or hold its one CPU, and no figure changes. Some fixes hold everywhere:
a body sent without a length is counted, a request through a proxy is never this computer's, and the last inputs keep
only what the run read."""

import http.client
import io
import json
import threading
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageFile
from sqlalchemy import func, inspect, select

from app import limits, picture
from app.db import LastInputs, Result
from app.limits import RateLimiter
from app.main import create_app
from test_api import JOB, local
from test_demo import HOST, _dist, visitor


@pytest.fixture
def demo(monkeypatch, tmp_path):
    monkeypatch.setenv("EMBROIDERY_DEMO", "1")
    monkeypatch.setenv("EMBROIDERY_ALLOWED_HOSTS", HOST)
    return create_app(_dist(tmp_path), db_url=f"sqlite:///{tmp_path / 'demo.sqlite'}")


def _png(width: int, height: int) -> bytes:
    """A flat white picture with one dark square: a few KB as a file, width x height pixels once decoded."""
    image = Image.new("RGB", (width, height), (255, 255, 255))
    image.paste((20, 40, 160), (width // 3, height // 3, 2 * width // 3, 2 * height // 3))
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


# ---------------------------------------------------------------- pictures

def test_a_picture_over_12_megapixels_is_refused_on_the_demo_from_its_header(demo, monkeypatch):
    data = _png(4000, 3100)  # 12.4 million pixels
    assert len(data) < 200_000
    loads = []
    real_load = ImageFile.ImageFile.load
    monkeypatch.setattr(ImageFile.ImageFile, "load", lambda self: loads.append(1) or real_load(self))
    r = visitor(demo).post("/api/picture?name=logo.png", content=data)
    assert r.status_code == 422, r.text
    assert r.json()["detail"] == {"error": "too_many_pixels", "field": "picture", "params": {"maximum_mp": 12}}
    assert loads == []  # refused before a pixel was decoded
    # 12 million pixels exactly is read as anywhere else.
    assert visitor(demo).post("/api/picture?name=logo.png", content=_png(4000, 3000)).status_code == 200


def test_off_the_demo_the_same_picture_reads_and_a_demo_picture_gives_the_same_estimate(app, demo):
    data = _png(4000, 3100)
    off = local(app).post("/api/picture?name=logo.png", content=data)
    assert off.status_code == 200, off.text
    small = _png(1600, 1200)
    on_read = visitor(demo).post("/api/picture?name=logo.png", content=small).json()
    off_read = local(app).post("/api/picture?name=logo.png", content=small).json()
    assert on_read == off_read


def test_on_the_demo_two_picture_or_design_file_reads_run_at_a_time(demo, monkeypatch):
    running, most, lock = [0], [0], threading.Lock()

    def slow(*args):
        with lock:
            running[0] += 1
            most[0] = max(most[0], running[0])
        time.sleep(0.3)
        with lock:
            running[0] -= 1
        return {"name": "x"}

    monkeypatch.setattr(picture, "read_picture", slow)
    monkeypatch.setattr("app.designfile.read_dst", slow)
    paths = ["/api/picture?name=a.png", "/api/design-file?name=a.dst"] * 3
    threads = [threading.Thread(target=lambda p=p: visitor(demo, address=f"198.51.100.{len(p)}").post(p, content=b"x"))
               for p in paths]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert most[0] == 2


def test_off_the_demo_the_reads_are_not_held_to_two(app, monkeypatch):
    running, most, lock = [0], [0], threading.Lock()

    def slow(*args):
        with lock:
            running[0] += 1
            most[0] = max(most[0], running[0])
        time.sleep(0.3)
        with lock:
            running[0] -= 1
        return {"name": "x"}

    monkeypatch.setattr(picture, "read_picture", slow)
    threads = [threading.Thread(target=lambda: local(app).post("/api/picture?name=a.png", content=b"x"))
               for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert most[0] > 2


# ---------------------------------------------------------------- request bodies

def _chunked(server, path: str, body: bytes) -> tuple[int, dict]:
    host, port = server
    connection = http.client.HTTPConnection(host, port, timeout=30)
    try:
        connection.putrequest("POST", path)
        connection.putheader("Content-Type", "application/json")
        connection.putheader("Transfer-Encoding", "chunked")
        connection.endheaders()
        for start in range(0, len(body), 64_000):
            piece = body[start:start + 64_000]
            connection.send(f"{len(piece):x}\r\n".encode() + piece + b"\r\n")
        connection.send(b"0\r\n\r\n")
        response = connection.getresponse()
        return response.status, json.loads(response.read() or b"null")
    finally:
        connection.close()


def test_a_body_sent_without_a_length_is_counted_and_refused_past_the_limit(server):
    padded = json.dumps({"inputs": JOB}).encode()[:-1] + b" " * 1_100_000 + b"}"
    status, answer = _chunked(server, "/api/calculate", padded)
    assert status == 413, answer
    assert answer["detail"] == {"error": "too_large"}
    status, answer = _chunked(server, "/api/preview", padded)
    assert status == 413, answer
    # Under the limit, the same chunked body runs as before.
    status, answer = _chunked(server, "/api/preview", json.dumps({"inputs": JOB}).encode())
    assert status == 200, answer


def test_a_design_file_sent_without_a_length_is_refused_in_the_words_of_the_file(server):
    status, answer = _chunked(server, "/api/design-file?name=a.dst", b"LA:" + b"\0" * 1_100_000)
    assert status == 413
    assert answer["detail"]["error"] == "file_too_large"


# ---------------------------------------------------------------- what the store keeps

def test_a_color_row_with_a_key_of_its_own_is_refused(app):
    rows = [{"stitches": 6000, "thread_item_id": "thread-1"}, {"stitches": 4000, "note": "x" * 1000}]
    r = local(app).post("/api/calculate", json={"inputs": {**JOB, "stitches_per_color": rows}})
    assert r.status_code == 422, r.text
    assert r.json()["detail"]["error"] == "unknown_input"
    assert r.json()["detail"]["field"] == "stitches_per_color.2.note"


def test_the_last_inputs_keep_what_the_run_read_not_what_was_sent(app):
    c = local(app)
    padded = {**JOB, "stitches": "0" * 500_000 + "10000", "compare_heads": "4", "product": "  Cap 7  "}
    r = c.post("/api/calculate", json={"inputs": padded})
    assert r.status_code == 200, r.text
    last = c.get("/api/last-inputs").json()["inputs"]
    assert last["stitches"] == "10000" and last["compare_heads"] == "4" and last["product"] == "Cap 7"
    assert len(json.dumps(last)) < 1000
    # The same figures as the job typed plainly.
    plain = c.post("/api/preview", json={"inputs": {**JOB, "compare_heads": "4", "product": "Cap 7"}}).json()
    assert r.json()["output"] == plain["output"]


def test_on_the_demo_each_visitor_keeps_their_newest_runs_and_the_demo_a_bounded_store(demo, monkeypatch):
    monkeypatch.setattr(limits, "DEMO_RUNS_PER_VISITOR", 3)
    monkeypatch.setattr(limits, "DEMO_RUNS_TOTAL", 5)
    monkeypatch.setattr(limits, "DEMO_LAST_INPUTS_TOTAL", 2)
    a, b, c = (visitor(demo, address=f"203.0.113.{n}") for n in (1, 2, 3))
    ids = [a.post("/api/calculate", json={"name": f"A{n}", "inputs": JOB}).json()["id"] for n in range(5)]
    assert [r["id"] for r in a.get("/api/results").json()] == ids[:-4:-1]
    assert a.get(f"/api/results/{ids[0]}").status_code == 404
    b_ids = [b.post("/api/calculate", json={"inputs": JOB}).json()["id"] for _ in range(3)]
    with demo.state.sessionmaker() as db:
        assert db.scalar(select(func.count()).select_from(Result)) == 5
    # The demo's oldest runs go first: A's oldest kept run made room for B's.
    assert [r["id"] for r in a.get("/api/results").json()] == ids[:-3:-1]
    assert [r["id"] for r in b.get("/api/results").json()] == b_ids[::-1]
    c.post("/api/calculate", json={"inputs": JOB})
    with demo.state.sessionmaker() as db:
        assert db.scalar(select(func.count()).select_from(LastInputs)) == 2
    assert a.get("/api/last-inputs").json()["inputs"] is None
    assert b.get("/api/last-inputs").json()["inputs"] == JOB


def test_the_real_caps_are_the_documented_ones():
    assert (limits.DEMO_RUNS_PER_VISITOR, limits.DEMO_RUNS_TOTAL, limits.DEMO_LAST_INPUTS_TOTAL) == (50, 5000, 5000)
    assert (limits.DEMO_REQUESTS_PER_MINUTE, limits.DEMO_PREVIEWS_PER_MINUTE, limits.DEMO_HEAVY_AT_ONCE,
            picture.DEMO_MAX_PIXELS) == (60, 300, 2, 12_000_000)


def test_off_the_demo_no_saved_result_is_deleted(app, monkeypatch):
    monkeypatch.setattr(limits, "DEMO_RUNS_PER_VISITOR", 1)
    monkeypatch.setattr(limits, "DEMO_RUNS_TOTAL", 1)
    c = local(app)
    for _ in range(3):
        c.post("/api/calculate", json={"inputs": JOB})
    assert len(c.get("/api/results").json()) == 3


def test_the_visitor_column_has_an_index_and_an_older_store_gets_it(tmp_path):
    from sqlalchemy import create_engine, text
    path = tmp_path / "old.sqlite"
    create_app(_dist(tmp_path), db_url=f"sqlite:///{path}")
    engine = create_engine(f"sqlite:///{path}")
    assert [ix["column_names"] for ix in inspect(engine).get_indexes("results")] == [["visitor"]]
    with engine.begin() as conn:
        conn.execute(text("DROP INDEX ix_results_visitor"))
        conn.execute(text("ALTER TABLE last_inputs DROP COLUMN saved_at"))
    create_app(_dist(tmp_path), db_url=f"sqlite:///{path}")
    found = inspect(engine)
    assert [ix["column_names"] for ix in found.get_indexes("results")] == [["visitor"]]
    assert "saved_at" in {c["name"] for c in found.get_columns("last_inputs")}


# ---------------------------------------------------------------- the rate limit

RATED = [("POST", "/api/calculate", {"json": {"inputs": JOB}}), ("POST", "/api/preview", {"json": {"inputs": JOB}}),
         ("POST", "/api/picture/estimate", {"json": {"picture": {}}}),
         ("POST", "/api/picture?name=a.png", {"content": b"x"}), ("POST", "/api/design-file?name=a.dst", {"content": b"x"}),
         ("GET", "/api/results/1/export/csv", {})]


@pytest.mark.parametrize(("method", "path", "kwargs"), RATED)
def test_on_the_demo_a_client_past_its_requests_a_minute_gets_429(demo, method, path, kwargs):
    demo.state.rate_limiter = RateLimiter(limit=2)
    demo.state.preview_limiter = RateLimiter(limit=2)
    a = visitor(demo)
    for _ in range(2):
        assert a.request(method, path, **kwargs).status_code != 429
    r = a.request(method, path, **kwargs)
    assert r.status_code == 429
    assert r.json()["detail"] == {"error": "too_many_requests", "params": {"per_minute": 2}}
    # Reading a result or the settings is not counted.
    assert a.get("/api/settings").status_code == 200


def test_the_client_is_the_last_forwarded_address(demo):
    demo.state.preview_limiter = RateLimiter(limit=1)
    a = visitor(demo)
    body = {"inputs": JOB}
    assert a.post("/api/preview", json=body, headers={"X-Forwarded-For": "1.1.1.1, 192.0.2.5"}).status_code == 200
    # A different first address the client wrote itself does not make it a new client.
    r = a.post("/api/preview", json=body, headers={"X-Forwarded-For": "2.2.2.2, 192.0.2.5"})
    assert r.status_code == 429
    assert a.post("/api/preview", json=body, headers={"X-Forwarded-For": "192.0.2.6"}).status_code == 200


def test_off_the_demo_nothing_is_rate_limited(app):
    app.state.rate_limiter = app.state.preview_limiter = RateLimiter(limit=1)
    c = local(app)
    assert [c.post("/api/preview", json={"inputs": JOB}).status_code for _ in range(3)] == [200, 200, 200]


def test_the_rate_table_drops_idle_clients_and_stays_bounded():
    clock = [0.0]
    limiter = RateLimiter(limit=2, window_s=60, max_keys=3, clock=lambda: clock[0])
    assert all(limiter.allow(k) for k in ("a", "b", "c"))
    assert not limiter.allow("d")  # full: a new client waits until one goes idle
    assert len(limiter) == 3
    clock[0] = 61
    assert limiter.allow("d")
    assert len(limiter) == 1
    assert limiter.allow("d") and not limiter.allow("d")
    clock[0] = 122
    assert limiter.allow("d")


# ---------------------------------------------------------------- solo mode, the cookie and HSTS

@pytest.mark.parametrize("header", ["X-Forwarded-For", "X-Forwarded-Proto", "X-Forwarded-Host", "Forwarded"])
def test_a_request_through_a_proxy_is_never_this_computer_for_solo_mode(app, header):
    c = local(app)
    assert c.get("/api/settings").status_code == 200
    value = "https" if header == "X-Forwarded-Proto" else "127.0.0.1" if header == "X-Forwarded-For" else "localhost"
    r = c.get("/api/settings", headers={header: value})
    assert r.status_code == 403
    assert r.json()["detail"]["error"] == "solo_this_computer"


def test_on_the_demo_the_cookie_is_secure_and_hsts_is_sent_even_over_plain_http(demo):
    plain = visitor(demo, host="127.0.0.1", scheme="http")
    r = plain.get("/api/me")
    assert "Secure" in r.headers["set-cookie"]
    for path in ("/api/me", "/api/health", "/"):
        assert plain.get(path).headers["strict-transport-security"] == "max-age=31536000"


def test_off_the_demo_without_the_cookie_switch_no_hsts(app):
    assert "strict-transport-security" not in local(app).get("/api/health").headers


def test_the_demo_line_names_the_kept_runs():
    root = Path(__file__).resolve().parents[2]
    for lang, words in (("en", "the demo keeps up to your last 50 runs"), ("es", "la demostración guarda hasta sus últimos 50 cálculos")):
        messages = json.loads((root / "frontend" / "src" / "locales" / f"{lang}.json").read_text(encoding="utf-8"))
        assert words in messages["results"]["demoAddOnly"]
        assert "too_many_requests" in messages["errors"]


# ---------------------------------------------------------------- review findings (Dec 25)

def test_previews_have_their_own_budget_of_300_a_minute_and_saving_keeps_its_60(demo):
    a = visitor(demo)
    body = {"inputs": JOB}
    answers = [a.post("/api/preview", json=body).status_code for _ in range(300)]
    assert answers == [200] * 300
    # 300 previews used none of the 60 a minute that saving, running and exporting share.
    saved = a.post("/api/calculate", json=body)
    assert saved.status_code == 200, saved.text
    assert a.get(f"/api/results/{saved.json()['id']}/export/csv").status_code == 200
    r = a.post("/api/preview", json=body)
    assert r.status_code == 429
    assert r.json()["detail"] == {"error": "too_many_requests", "params": {"per_minute": 300}}


def test_a_new_client_when_the_rate_table_is_full_is_told_the_demo_is_busy(demo):
    demo.state.rate_limiter = RateLimiter(limit=60, max_keys=1)
    assert visitor(demo, address="203.0.113.1").post("/api/calculate", json={"inputs": JOB}).status_code == 200
    r = visitor(demo, address="203.0.113.2").post("/api/calculate", json={"inputs": JOB})
    assert r.status_code == 429
    assert r.json()["detail"] == {"error": "demo_busy"}
    root = Path(__file__).resolve().parents[2]
    words = {"en": "The demo is busy; please try again in a minute.",
             "es": "La demostración está ocupada; por favor, vuelva a intentarlo en un minuto."}
    for lang, line in words.items():
        messages = json.loads((root / "frontend" / "src" / "locales" / f"{lang}.json").read_text(encoding="utf-8"))
        assert messages["errors"]["demo_busy"] == line


def test_on_the_demo_pdf_and_xlsx_exports_run_two_at_a_time(demo, monkeypatch):
    from app import exports
    running, most, lock = [0], [0], threading.Lock()

    def slow(*args):
        with lock:
            running[0] += 1
            most[0] = max(most[0], running[0])
        time.sleep(0.3)
        with lock:
            running[0] -= 1
        return b"x"

    monkeypatch.setattr(exports, "to_pdf", slow)
    monkeypatch.setattr(exports, "to_xlsx", slow)
    jobs = []
    for n, fmt in enumerate(("pdf", "xlsx") * 3):
        client = visitor(demo, address=f"203.0.113.{20 + n}")
        rid = client.post("/api/calculate", json={"inputs": JOB}).json()["id"]
        jobs.append((client, f"/api/results/{rid}/export/{fmt}"))
    answers = []
    threads = [threading.Thread(target=lambda c=c, p=p: answers.append(c.get(p).status_code)) for c, p in jobs]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert answers == [200] * 6
    assert most[0] == 2


def _post(port: int, path: str, body: bytes, out: list, timeout: float = 30) -> None:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        connection.request("POST", path, body=body, headers={"Content-Type": "application/octet-stream"})
        out.append(connection.getresponse().status)
    finally:
        connection.close()


def test_on_the_demo_a_waiting_upload_is_not_read_and_holds_no_worker_thread(monkeypatch, tmp_path):
    """Two uploads hold the demo's two places; a third waits on the event loop with its body unread, and a route that
    needs a worker thread (/api/me) still answers, on a server whose pool has only three threads."""
    import anyio.to_thread
    import uvicorn
    from starlette.requests import Request

    monkeypatch.setenv("EMBROIDERY_DEMO", "1")
    demo_app = create_app(_dist(tmp_path), db_url=f"sqlite:///{tmp_path / 'demo.sqlite'}")
    inside, release, lock = [], threading.Event(), threading.Lock()

    def held(data, name, *rest):
        with lock:
            inside.append(name)
        release.wait(20)
        return {"name": name}

    monkeypatch.setattr(picture, "read_picture", held)
    read = []
    real_stream = Request.stream

    def stream(self):
        read.append(self.query_params.get("name"))
        return real_stream(self)

    monkeypatch.setattr(Request, "stream", stream)

    async def small_pool(scope, receive, send):
        anyio.to_thread.current_default_thread_limiter().total_tokens = 3
        await demo_app(scope, receive, send)

    listener = socket_listener()
    port = listener.getsockname()[1]
    running = uvicorn.Server(uvicorn.Config(small_pool, log_level="warning", lifespan="off"))
    server = threading.Thread(target=running.run, kwargs={"sockets": [listener]}, daemon=True)
    server.start()
    statuses, threads = [], []
    try:
        deadline = time.monotonic() + 10
        while not running.started and time.monotonic() < deadline:
            time.sleep(0.01)
        for name in ("a.png", "b.png"):
            threads.append(threading.Thread(target=_post, args=(port, f"/api/picture?name={name}", b"x" * 1000,
                                                                statuses)))
            threads[-1].start()
        deadline = time.monotonic() + 10
        while len(inside) < 2 and time.monotonic() < deadline:
            time.sleep(0.01)
        assert sorted(inside) == ["a.png", "b.png"]
        threads.append(threading.Thread(target=_post, args=(port, "/api/picture?name=c.png", b"x" * 1000, statuses)))
        threads[-1].start()
        time.sleep(0.5)
        me = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        me.request("GET", "/api/me")
        assert me.getresponse().status == 200  # the third upload holds no worker thread while it waits
        me.close()
        assert "c.png" not in read  # its body waits, unread, until a place frees
        release.set()
        for t in threads:
            t.join(20)
        assert statuses == [200, 200, 200]
        assert "c.png" in read and "c.png" in inside
    finally:
        release.set()
        running.should_exit = True
        server.join(timeout=10)
        listener.close()


def socket_listener():
    import socket
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    return listener
