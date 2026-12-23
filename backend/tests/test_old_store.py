"""A database an older version made opens and exports through the real server (owner's sweep, Dec 23).

Each fixture under tests/fixtures/old_stores holds the rows one commit's own backend wrote: its seed settings version,
some saved results and the last inputs, made by running that commit and saving through its API (made-up orders, the
seed file's placeholder values). The test writes them into a fresh database file in the shape every version before
Dec 23 shares (settings_versions without by_app, the one column added since the first build), starts today's app on
it, and reads every screen and export: nothing crashes, a value the older result did not record says so, and no figure
is made up.
"""

import csv
import io
import json
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy import create_engine, inspect, text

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
        # The shape before Dec 23: no by_app column, which today's app adds at start.
        conn.execute(text("ALTER TABLE settings_versions DROP COLUMN by_app"))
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


@pytest.mark.parametrize("era", ["f12c198", "7f48436", "6e3216b"])
def test_a_result_that_recorded_no_shift_length_says_its_per_shift_figures_assume_8_h(tmp_path, era):
    # Saved before the shift length existed (Dec 20): its per-shift figures stand on the seed file's 8 h, and the page
    # and every export say so instead of presenting them as recorded.
    c = old_store(tmp_path, era)
    en = "Per-shift figures assume an 8 h shift: this result did not record a shift length"
    es = "Las cifras por turno suponen un turno de 8 h: este resultado no registró la duración del turno"
    view = c.get("/api/results/1?lang=en&units=us").json()
    assert view["shift_not_recorded"] is True and view["output"]["rate"]["shift_hours"] == 8
    assert any(row[1] == en for row in view["shown"]["rows"])
    for lang, words in (("en", en), ("es", es)):
        got = c.get(f"/api/results/1/export/csv?lang={lang}").content.decode("utf-8-sig")
        assert words in got
        text = pdf_text(c.get(f"/api/results/1/export/pdf?lang={lang}").content).replace("\n", " ")
        assert words in " ".join(text.split())
        book = load_workbook(io.BytesIO(c.get(f"/api/results/1/export/xlsx?lang={lang}").content))
        cells = [str(cell.value) for ws in book.worksheets for row in ws.iter_rows() for cell in row if cell.value]
        assert any(words in v for v in cells)


def test_a_result_that_recorded_its_shift_length_carries_no_assumed_shift_note(tmp_path):
    c = old_store(tmp_path, "7c41f6a")
    view = c.get("/api/results/1?lang=en&units=us").json()
    assert view["shift_not_recorded"] is False
    assert "this result did not record a shift length" not in c.get("/api/results/1/export/csv?lang=en").text


def test_a_dec_16_waste_warning_names_no_one_thread(tmp_path):
    # Before Dec 17 one thread waste served every item and the bobbin; its warning was stored on that shared setting.
    rows = json.loads((FIXTURES / "f12c198.json").read_text(encoding="utf-8"))
    rows["results"][0]["output"]["warnings"] = [
        {"code": "waste_outside", "row": "thread_waste_percent", "params": {"value": 35}}]
    c = old_store(tmp_path, "edited", rows)
    en = c.get("/api/results/1?lang=en&units=us").json()["shown"]["warnings"]
    es = c.get("/api/results/1?lang=es&units=us").json()["shown"]["warnings"]
    assert en == [["Thread waste", "Thread waste of 35% is outside 5 to 30%."]]
    assert es == [["Desperdicio de hilo", "El desperdicio de hilo de 35% está fuera de 5 a 30%."]]
    assert "bobbin" not in c.get("/api/results/1/export/csv?lang=en").text.lower().split("warnings")[-1]


def test_an_older_store_gets_the_by_app_column_with_no_stored_value_changed(tmp_path):
    c = old_store(tmp_path, "6e3216b")
    path = tmp_path / "6e3216b.sqlite"
    cols = {col["name"] for col in inspect(create_engine(f"sqlite:///{path}")).get_columns("settings_versions")}
    assert "by_app" in cols
    # The upgrades today's app saved are marked; the seed version the older app saved keeps its English words
    versions = c.get("/api/settings/versions").json()
    assert versions[-1]["saved_by_code"] == "seed"
    engine = create_engine(f"sqlite:///{path}")
    with engine.connect() as conn:
        seed = conn.execute(text("SELECT saved_by, note, by_app FROM settings_versions WHERE version = 1")).one()
    assert tuple(seed) == ("seed file", "defaults from the seed file", 0)


def test_a_person_named_like_the_app_or_a_note_typed_as_a_code_stays_as_written(tmp_path):
    rows = json.loads((FIXTURES / "6e3216b.json").read_text(encoding="utf-8"))
    seed = rows["settings_versions"][0]
    # Older rows a person saved: a person named "upgrade" or "seed file" with their own note, and a typed "code:" note
    rows["settings_versions"] += [
        {**seed, "version": 2, "saved_by": "upgrade", "note": "raised the speed"},
        {**seed, "version": 3, "saved_by": "seed file", "note": "code:seed"},
        {**seed, "version": 4, "saved_by": "admin", "note": "code:upgrade_shift_hours"},
    ]
    c = old_store(tmp_path, "edited", rows)
    by_version = {v["version"]: v for v in c.get("/api/settings/versions").json()}
    assert by_version[1]["saved_by_code"] == "seed" and by_version[1]["note_code"] == "seed"
    assert (by_version[2]["saved_by"], by_version[2]["saved_by_code"]) == ("upgrade", None)
    assert (by_version[2]["note"], by_version[2]["note_code"]) == ("raised the speed", None)
    assert (by_version[3]["saved_by"], by_version[3]["note"], by_version[3]["note_code"]) == \
        ("seed file", "code:seed", None)
    assert (by_version[4]["note"], by_version[4]["note_code"]) == ("code:upgrade_shift_hours", None)
