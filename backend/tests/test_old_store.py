"""A database an older version made opens and exports through the real server (owner's sweep, Dec 23).

Each fixture under tests/fixtures/old_stores holds the rows one commit's own backend wrote: its seed settings version,
some saved results and the last inputs, made by running that commit and saving through its API (made-up orders, the
seed file's placeholder values). The test writes them into a fresh database file in the shape every version shares (no
column was added since the first build), starts today's app on it, and reads every screen and export: nothing
crashes, a value the older result did not record says so, and no figure is made up.
"""

import csv
import io
import json
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app import db as store
from app.main import create_app
from pdftext import pdf_text

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "old_stores"
# Dec 16 (before per-item waste and the heads compared), Dec 17 (before "Heads compared, up to" was recorded),
# Dec 20 (the operator model before the head's wait), Dec 21 (the first picture reader).
ERAS = ["f12c198", "7f48436", "6e3216b", "7c41f6a"]


def _when(text: str) -> datetime:
    return datetime.fromisoformat(text)


def old_store(tmp_path: Path, era: str, rows: dict | None = None) -> TestClient:
    rows = rows or json.loads((FIXTURES / f"{era}.json").read_text(encoding="utf-8"))
    path = tmp_path / f"{era}.sqlite"
    engine = create_engine(f"sqlite:///{path}")
    store.Base.metadata.create_all(engine)
    with engine.begin() as conn:
        conn.execute(store.AppState.__table__.insert(), [{"id": 1, "mode": "solo"}])
        conn.execute(store.SettingsVersion.__table__.insert(),
                     [{**v, "saved_at": _when(v["saved_at"])} for v in rows["settings_versions"]])
        conn.execute(store.Result.__table__.insert(), [{**r, "run_at": _when(r["run_at"])} for r in rows["results"]])
        if rows["last_inputs"]:
            conn.execute(store.LastInputs.__table__.insert(), rows["last_inputs"])
    engine.dispose()
    site = tmp_path / "dist"
    site.mkdir(exist_ok=True)
    (site / "index.html").write_text("<!doctype html><title>the page</title>")
    return TestClient(create_app(site, f"sqlite:///{path}"), base_url="http://127.0.0.1:8712",
                      client=("127.0.0.1", 50000), headers={"Origin": "http://127.0.0.1:8712"})


@pytest.mark.parametrize("era", ERAS)
def test_an_older_store_opens_every_saved_result_and_export_in_both_languages(tmp_path, era):
    c = old_store(tmp_path, era)
    settings = c.get("/api/settings")
    assert settings.status_code == 200
    # The app's own versions read as codes, never as English words the Spanish page cannot translate
    versions = c.get("/api/settings/versions").json()
    assert versions[-1]["saved_by_code"] == "seed" and versions[-1]["note_code"] == "seed"
    assert all(v["saved_by"] == "" and v["note"] == "" for v in versions)
    assert all(v["saved_by_code"] in ("seed", "upgrade") for v in versions)
    results = c.get("/api/results").json()
    assert results
    for row in results:
        # Every time comes with its UTC offset, so the page shows it in local time
        assert row["run_at"].endswith("+00:00")
        n = row["id"]
        for lang in ("en", "es"):
            for units in ("us", "metric"):
                view = c.get(f"/api/results/{n}?lang={lang}&units={units}")
                assert view.status_code == 200, (era, n, lang, units, view.text[:200])
                for fmt in ("csv", "xlsx", "pdf"):
                    got = c.get(f"/api/results/{n}/export/{fmt}?lang={lang}&units={units}")
                    assert got.status_code == 200, (era, n, fmt, lang, units)
        for purpose in ("bom", "crp"):
            assert c.get(f"/api/results/{n}/export/json?purpose={purpose}").status_code == 200
    # A new run still works on the upgraded settings
    assert c.post("/api/calculate", json={"inputs": {"stitches": 7340, "colors": 1, "quantity": 2100}}).status_code == 200


def test_a_dec_16_result_reads_its_recorded_waste_and_says_the_heads_compared_were_not_recorded(tmp_path):
    c = old_store(tmp_path, "f12c198")
    view = c.get("/api/results/1?lang=es&units=us").json()
    # The waste the run used, recorded then as one thread waste for every item, reads on each item: 20%
    settings = {row[0]: row[1] for row in view["shown"]["settings"]}
    assert settings["Hilo de bordado 1 (Color 1): Desperdicio de hilo"] == "20"
    assert settings["Desperdicio de hilo"] == "20"
    # No heads compared then: the table says so instead of showing an empty grid or a made-up row
    assert view["shown"]["heads"] == [] and view["shown"]["heads_note"] == "no registrado"
    rows = list(csv.reader(io.StringIO(c.get("/api/results/1/export/csv?lang=es").content.decode("utf-8-sig"))))
    heads_at = rows.index(["Cabezas comparadas"])
    assert rows[heads_at + 2][0] == "no registrado"
    # A result saved unnamed reads as an order in each language
    assert view["name"] == "Orden 1"
    # Its warnings name their field in words
    warnings = c.get("/api/results/4?lang=es&units=us").json()["shown"]["warnings"]
    assert warnings and all(":" not in w[0] or w[0].startswith("Hilo") for w in warnings)
    assert not any(w[0] in ("layers", "stitches_per_color", "thread_waste_percent") for w in warnings)


def test_a_dec_20_result_says_the_heads_wait_was_not_recorded_never_zero(tmp_path):
    c = old_store(tmp_path, "6e3216b")
    view = c.get("/api/results/1?lang=en&units=us").json()
    wait = next(row for row in view["shown"]["rows"] if row[1] == "Head waiting per piece")
    assert wait[2] == "not recorded"
    assert all(f["code"] != "head_wait" for s in view["math"] for f in s["formulas"])
    text = pdf_text(c.get("/api/results/1/export/pdf?lang=en").content).replace("\n", " ")
    assert "How long a head waits for its operator: not recorded" in text
    assert "Heads don't wait" not in text
    flags = c.get("/api/results/1/export/json?purpose=crp").json()["flags"]
    assert "Not recorded: operator time (saved before the operator model)" not in flags


def test_a_dec_17_result_says_how_far_its_heads_were_compared_was_not_recorded(tmp_path):
    c = old_store(tmp_path, "7f48436")
    text = pdf_text(c.get("/api/results/1/export/pdf?lang=es").content)
    assert "Comparar hasta\nno registrado" in text
    flags = c.get("/api/results/1/export/json?purpose=crp").json()["flags"]
    assert "Not recorded: operator time (saved before the operator model)" in flags


def test_a_picture_an_earlier_reader_measured_is_left_out_of_the_last_inputs_with_a_note(tmp_path):
    c = old_store(tmp_path, "7c41f6a")
    last = c.get("/api/last-inputs").json()
    assert last["picture_outdated"] is True and "picture" not in last["inputs"]
    # The numbers it filled stay, as typed values
    assert last["inputs"]["stitches"] and last["inputs"]["quantity"]


def test_an_older_machine_list_keeps_its_machines_and_the_settings_say_differs_from_todays_default(tmp_path):
    c = old_store(tmp_path, "7c41f6a")
    s = c.get("/api/settings").json()
    # A list a person edits is never added to: the Dec 21 list had machines 1 to 4, a Dec 16 one 1 to 3
    assert [m["id"] for m in s["lists"]["machines"]] == ["machine-1", "machine-2", "machine-3", "machine-4"]
    (tmp_path / "b").mkdir()
    assert [m["id"] for m in old_store(tmp_path / "b", "f12c198").get("/api/settings").json()["lists"]["machines"]] \
        == ["machine-1", "machine-2", "machine-3"]
    # The satin's high density the Dec 21 seed shipped (60) stays, and reads as differing from today's default (90)
    satin = s["settings"]["picture_satin_high"]
    assert satin["value"] == 60 and satin["default"] == 90 and satin["differs_from_default"] is True


def test_a_setting_description_key_an_older_store_lacks_is_read_from_the_seed_never_a_value(tmp_path):
    # Edit a stored JSON in a temp copy, as an older seed without the hours' note would have stored it
    rows = json.loads((FIXTURES / "7c41f6a.json").read_text(encoding="utf-8"))
    meta = rows["settings_versions"][0]["settings"]["machine_hours_per_week"]
    meta.pop("note")
    rows["settings_versions"][0]["settings"]["picture_satin_high"]["note"] = "published high"
    c = old_store(tmp_path, "edited", rows)
    s = c.get("/api/settings").json()["settings"]
    assert s["machine_hours_per_week"]["note"] == "blank: the legal weekly maximum for the plan year"
    assert s["machine_hours_per_week"]["value"] is None
    # A note the store has stays as stored, and its value is never moved to today's default
    assert s["picture_satin_high"]["note"] == "published high" and s["picture_satin_high"]["value"] == 60
