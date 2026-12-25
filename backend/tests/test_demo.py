"""The public demo (EMBROIDERY_DEMO=1), through the real app: each browser is its own anonymous PowerUser, nothing
shared is saved, nobody can lock the app, and the figures are those of the same run with the demo off."""

import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pdftext import pdf_text

from app.main import create_app

JOB = {"stitches": 10000, "colors": 5, "trims": 6, "logos": 1, "pieces_per_hoop": 1, "quantity": 1500,
       "hoop_id": "hoop-1", "layers": 1, "machine_id": "machine-2", "bobbin_id": "L"}
HOST = "embroidery-demo.example"


def _dist(tmp_path: Path) -> Path:
    dist = tmp_path / "dist"
    dist.mkdir(exist_ok=True)
    (dist / "index.html").write_text("<!doctype html><title>page</title>")
    return dist


@pytest.fixture
def demo(monkeypatch, tmp_path):
    monkeypatch.setenv("EMBROIDERY_DEMO", "1")
    monkeypatch.setenv("EMBROIDERY_ALLOWED_HOSTS", HOST)
    return create_app(_dist(tmp_path), db_url=f"sqlite:///{tmp_path / 'demo.sqlite'}")


def xlsx_text(content: bytes) -> str:
    """Every cell of every sheet of an XLSX export, as one text."""
    book = load_workbook(io.BytesIO(content))
    return " ".join(str(cell.value) for sheet in book.worksheets for row in sheet.iter_rows() for cell in row
                    if cell.value is not None)


def visitor(app, address="198.51.100.7", host=HOST, scheme="https") -> TestClient:
    """A browser somewhere else on the internet, with a cookie jar of its own, behind the host's HTTPS proxy."""
    return TestClient(app, base_url=f"{scheme}://{host}", client=(address, 50000))


def test_two_visitors_never_see_each_others_runs(demo):
    a, b = visitor(demo), visitor(demo, address="203.0.113.9")
    saved = a.post("/api/calculate", json={"name": "A's order", "inputs": JOB})
    assert saved.status_code == 200, saved.text
    rid = saved.json()["id"]
    assert [r["id"] for r in a.get("/api/results").json()] == [rid]
    assert b.get("/api/results").json() == []
    assert b.get(f"/api/results/{rid}").status_code == 404
    assert b.get(f"/api/results/{rid}").json()["detail"]["error"] == "no_such_result"
    for fmt in ("csv", "xlsx", "pdf", "json"):
        assert b.get(f"/api/results/{rid}/export/{fmt}").status_code == 404
    # A new visitor opens on the sample: no last inputs of anyone else's.
    assert b.get("/api/last-inputs").json() == {"inputs": None, "picture_outdated": False}
    assert a.get("/api/last-inputs").json()["inputs"] == JOB
    assert a.get(f"/api/results/{rid}").json()["name"] == "A's order"
    for fmt in ("csv", "xlsx", "pdf", "json"):
        assert a.get(f"/api/results/{rid}/export/{fmt}").status_code == 200


def test_the_visitor_cookie_is_http_only_lax_and_secure_and_its_id_never_shows(demo):
    a = visitor(demo)
    first = a.get("/api/me")
    cookie = first.headers["set-cookie"]
    assert cookie.startswith("emb_visitor=")
    assert "HttpOnly" in cookie and "SameSite=lax" in cookie and "Secure" in cookie
    vid = a.cookies["emb_visitor"]
    assert len(vid) >= 22
    # The cookie is kept: the next request sets no new one, and the same visitor keeps its runs.
    assert "set-cookie" not in a.get("/api/me").headers
    rid = a.post("/api/calculate", json={"inputs": JOB}).json()["id"]
    shown = [a.get("/api/me").text, a.get("/api/results").text, a.get(f"/api/results/{rid}").text]
    shown += [a.get("/api/last-inputs").text, a.get("/api/settings").text]
    for lang in ("en", "es"):
        export = f"/api/results/{rid}/export"
        shown += [a.get(f"{export}/{fmt}?lang={lang}").content.decode("utf-8-sig") for fmt in ("csv", "json")]
        shown += [a.get(f"{export}/json?purpose=crp").content.decode("utf-8")]
        shown.append(xlsx_text(a.get(f"{export}/xlsx?lang={lang}").content))
        shown.append(pdf_text(a.get(f"{export}/pdf?lang={lang}").content))
    assert len(shown) == 15
    assert not [text for text in shown if vid in text]
    # A cookie that is not an id the app gives is replaced by a new one, never kept.
    junk = visitor(demo)
    junk.cookies.set("emb_visitor", "x")
    assert junk.get("/api/me").headers["set-cookie"].startswith("emb_visitor=")
    # On the demo it is Secure even over plain HTTP: the demo's host serves HTTPS (security audit, Dec 25).
    plain = visitor(demo, host="127.0.0.1", scheme="http")
    assert "Secure" in plain.get("/api/me").headers["set-cookie"]


def test_the_visitor_cookie_is_secure_over_http_too_when_the_cookie_switch_says_so(monkeypatch, tmp_path):
    monkeypatch.setenv("EMBROIDERY_DEMO", "1")
    monkeypatch.setenv("EMBROIDERY_COOKIE_SECURE", "1")
    app = create_app(_dist(tmp_path), db_url=f"sqlite:///{tmp_path / 'secure.sqlite'}")
    plain = visitor(app, host="127.0.0.1", scheme="http")
    assert "Secure" in plain.get("/api/me").headers["set-cookie"]


def test_me_says_demo_and_poweruser_and_solo_even_when_the_store_says_team(demo):
    from app.db import AppState
    with demo.state.sessionmaker() as db:
        db.get(AppState, 1).mode = "team"
        db.commit()
    me = visitor(demo).get("/api/me").json()
    assert me == {"mode": "solo", "signed_in": True, "username": "solo", "role": "poweruser", "demo": True}
    s = visitor(demo).get("/api/settings").json()
    # PowerUser sees every setting, costs included, and reads them only: nothing shared is saved.
    assert s["shows_costs"] is True and s["read_only"] is True and "cone_price" in s["settings"]


def test_nobody_can_lock_the_app_or_save_what_every_visitor_shares(demo):
    a = visitor(demo)
    refused = [
        ("POST", "/api/mode", {"mode": "team", "username": "Intruder", "password": "a-long-test-password"}, "demo_no_accounts"),
        ("POST", "/api/session", {"username": "Intruder", "password": "a-long-test-password"}, "demo_no_accounts"),
        ("DELETE", "/api/session", None, "demo_no_accounts"),
        ("GET", "/api/users", None, "demo_no_accounts"),
        ("POST", "/api/users", {"username": "x", "password": "a-long-test-password", "role": "admin"}, "demo_no_accounts"),
        ("PATCH", "/api/users/1", {"role": "reader"}, "demo_no_accounts"),
        ("PUT", "/api/settings", {"settings": {"cone_price": 99}}, "demo_read_only"),
        ("PUT", "/api/settings", {"lists": {"thread_items": []}}, "demo_read_only"),
    ]
    for method, path, body, code in refused:
        r = a.request(method, path, json=body)
        assert r.status_code == 403, (method, path, r.text)
        assert r.json()["detail"] == {"error": code}
    assert a.get("/api/settings").json()["version"] == 1
    assert a.get("/api/me").json()["mode"] == "solo"


def test_the_demos_host_name_answers_and_an_unknown_one_is_refused(demo):
    assert visitor(demo).get("/api/health").json() == {"status": "ok"}
    assert visitor(demo, host="127.0.0.1", scheme="http").get("/api/health").status_code == 200
    r = visitor(demo, host="other.example").get("/api/health")
    assert r.status_code == 400 and r.json()["detail"]["error"] == "wrong_host"


def test_a_one_run_change_works_and_every_figure_equals_the_same_run_with_the_demo_off(demo, monkeypatch, tmp_path):
    body = {"name": "One-run", "inputs": JOB, "one_run": {"cone_price": 12.5, "machine_hours_per_week": 40}}
    on = visitor(demo).post("/api/calculate", json=body)
    assert on.status_code == 200, on.text
    monkeypatch.delenv("EMBROIDERY_DEMO")
    off_app = create_app(_dist(tmp_path), db_url=f"sqlite:///{tmp_path / 'off.sqlite'}")
    off = TestClient(off_app, base_url="http://127.0.0.1:8712", client=("127.0.0.1", 50000)).post(
        "/api/calculate", json=body)
    assert off.status_code == 200, off.text
    on_view, off_view = on.json(), off.json()
    assert on_view["one_run_changes"] == {"cone_price": 12.5, "machine_hours_per_week": 40}
    assert [s["name"] for s in on_view["settings"] if s["one_run"]] == ["cone_price", "machine_hours_per_week"]
    for key in ("output", "inputs", "settings", "shown", "math", "one_run_changes"):
        assert on_view[key] == off_view[key], key
    # The saved settings are left alone.
    assert visitor(demo).get("/api/settings").json()["settings"]["cone_price"]["value"] != 12.5


def test_reports_say_the_public_demo_not_this_computer(demo):
    a = visitor(demo)
    rid = a.post("/api/calculate", json={"inputs": JOB}).json()["id"]
    assert a.get(f"/api/results/{rid}").json()["on_demo"] is True
    for lang, words, computer in (("en", "the public demo", "this computer"), ("es", "la demostración pública", "esta computadora")):
        csv_text = a.get(f"/api/results/{rid}/export/csv?lang={lang}").content.decode("utf-8-sig")
        xlsx = xlsx_text(a.get(f"/api/results/{rid}/export/xlsx?lang={lang}").content)
        pdf = pdf_text(a.get(f"/api/results/{rid}/export/pdf?lang={lang}").content)
        for fmt, text in (("csv", csv_text), ("xlsx", xlsx), ("pdf", pdf)):
            assert words in text.lower() and computer not in text.lower(), (lang, fmt)


def test_a_run_made_on_the_demo_says_so_when_the_same_store_is_read_with_the_demo_off(demo, monkeypatch, tmp_path):
    rid = visitor(demo).post("/api/calculate", json={"inputs": JOB}).json()["id"]
    monkeypatch.delenv("EMBROIDERY_DEMO")
    off = create_app(_dist(tmp_path), db_url=f"sqlite:///{tmp_path / 'demo.sqlite'}")
    solo = TestClient(off, base_url="http://127.0.0.1:8712", client=("127.0.0.1", 50000))
    assert solo.get(f"/api/results/{rid}").json()["on_demo"] is True
    assert "the public demo" in solo.get(f"/api/results/{rid}/export/csv").content.decode("utf-8-sig")
    # The id stays out of a read with the demo off too, and the cookie the demo gives is not set.
    assert "visitor" not in solo.get(f"/api/results/{rid}").json()
    assert "emb_visitor" not in solo.get("/api/me").headers.get("set-cookie", "")


def test_with_the_demo_off_the_same_run_still_says_this_computer(app):
    solo = TestClient(app, base_url="http://127.0.0.1:8712", client=("127.0.0.1", 50000))
    rid = solo.post("/api/calculate", json={"inputs": JOB}).json()["id"]
    assert "on_demo" not in solo.get(f"/api/results/{rid}").json()
    assert "this computer" in solo.get(f"/api/results/{rid}/export/csv").content.decode("utf-8-sig")
    assert "this computer" in xlsx_text(solo.get(f"/api/results/{rid}/export/xlsx").content)
    assert "emb_visitor" not in solo.get("/api/me").headers.get("set-cookie", "")


def test_a_store_made_before_the_visitor_column_gets_it_and_opens(tmp_path):
    from sqlalchemy import create_engine, inspect, text
    path = tmp_path / "old.sqlite"
    create_app(_dist(tmp_path), db_url=f"sqlite:///{path}")
    engine = create_engine(f"sqlite:///{path}")
    with engine.begin() as conn:
        # A store from before the column had no index on it either (Dec 25).
        conn.execute(text("DROP INDEX ix_results_visitor"))
        conn.execute(text("ALTER TABLE results DROP COLUMN visitor"))
    assert "visitor" not in {c["name"] for c in inspect(engine).get_columns("results")}
    reopened = create_app(_dist(tmp_path), db_url=f"sqlite:///{path}")
    assert "visitor" in {c["name"] for c in inspect(engine).get_columns("results")}
    solo = TestClient(reopened, base_url="http://127.0.0.1:8712", client=("127.0.0.1", 50000))
    assert solo.post("/api/calculate", json={"inputs": JOB}).status_code == 200


def test_the_suites_own_app_is_never_the_demo_even_from_a_shell_with_the_switch_exported(app):
    # conftest clears EMBROIDERY_DEMO for the run; run the suite with it exported to see this hold.
    assert app.state.demo is False
    solo = TestClient(app, base_url="http://127.0.0.1:8712", client=("127.0.0.1", 50000))
    assert "demo" not in solo.get("/api/me").json()
