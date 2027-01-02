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


def test_an_older_machine_list_keeps_its_machines(tmp_path):
    c = old_store(tmp_path, "7c41f6a")
    s = c.get("/api/settings").json()
    # A list a person edits is never added to: the Dec 21 list had machines 1 to 4, a Dec 16 one 1 to 3
    assert [m["id"] for m in s["lists"]["machines"]] == ["machine-1", "machine-2", "machine-3", "machine-4"]
    (tmp_path / "b").mkdir()
    assert [m["id"] for m in old_store(tmp_path / "b", "f12c198").get("/api/settings").json()["lists"]["machines"]] \
        == ["machine-1", "machine-2", "machine-3"]


def test_a_setting_description_key_an_older_store_lacks_is_read_from_the_seed_never_a_value(tmp_path):
    # Edit a stored JSON in a temp copy, as an older seed without the hours' note would have stored it
    rows = json.loads((FIXTURES / "7c41f6a.json").read_text(encoding="utf-8"))
    meta = rows["settings_versions"][0]["settings"]["machine_hours_per_week"]
    meta.pop("note")
    # The Dec 21 seed's satin of 60, kept, with a note a person wrote in place of the seed's
    rows["settings_versions"][0]["settings"]["picture_satin_high"].update(value=60, note=PERSONS_NOTE)
    c = old_store(tmp_path, "edited", rows)
    s = c.get("/api/settings").json()["settings"]
    assert s["machine_hours_per_week"]["note"] == "blank: the legal weekly maximum for the plan year"
    assert s["machine_hours_per_week"]["value"] is None
    # A note the store has stays as stored, and its value is never moved to today's default: a 60 with a person's
    # note is the person's setting, which the one-time picture upgrade leaves (owner, D5, Dec 23)
    assert s["picture_satin_high"]["note"] == PERSONS_NOTE and s["picture_satin_high"]["value"] == 60


PERSONS_NOTE = "our own sample: 60 holds on twill"


# The per-shift figures and the shift length, as the result table names them, and the sentence the assume line used to
# say (removed by the owner's D6, Dec 23).
SHIFT_ROWS = {"en": ["Shift length", "Pieces per shift, per head", "Pieces per shift, per operator",
                     "Pieces per shift, whole job", "Shifts for the order"],
              "es": ["Duración del turno", "Piezas por turno, por cabeza", "Piezas por turno, por operador",
                     "Piezas por turno, todo el trabajo", "Turnos para la orden"]}
NOT_RECORDED = {"en": "not recorded", "es": "no registrado"}
ASSUMED = ("assume an 8 h shift", "suponen un turno de 8 h", "did not record a shift length",
           "no registró la duración")


def _flat(text: str) -> str:
    return " ".join(text.replace("\n", " ").split())


@pytest.mark.parametrize("era", ["f12c198", "7f48436", "6e3216b"])
def test_a_result_that_recorded_no_shift_length_shows_not_recorded_on_the_page(tmp_path, era):
    # Saved before the shift length existed (Dec 20): the page's result table and math say "not recorded" in place of
    # every per-shift figure and the shift length, never a figure at the seed file's 8 h (owner, D6, Dec 23).
    c = old_store(tmp_path, era)
    for lang in ("en", "es"):
        view = c.get(f"/api/results/1?lang={lang}&units=us").json()
        rate = view["output"]["rate"]
        assert [rate[k] for k in ("shift_hours", "per_head_shift", "per_job_shift", "shifts_for_order")] == [None] * 4
        assert rate["per_head_hour"] > 0
        assert "shift_not_recorded" not in view
        rows = {row[1]: row for row in view["shown"]["rows"]}
        for name in SHIFT_ROWS[lang]:
            if name in rows:
                assert NOT_RECORDED[lang] in rows[name], (lang, name, rows[name])
        for name in (SHIFT_ROWS[lang][0], SHIFT_ROWS[lang][1], SHIFT_ROWS[lang][3], SHIFT_ROWS[lang][4]):
            assert name in rows, (lang, name)
        assert not any(a in json.dumps(view, ensure_ascii=False) for a in ASSUMED)
        rate_step = next(step for step in view["math"] if step["key"] == "rate")
        assert NOT_RECORDED[lang] in rate_step["note"]
        assert [f["code"] for f in rate_step["formulas"]] == ["head_pieces_hour"]


@pytest.mark.parametrize("era", ["f12c198", "7f48436", "6e3216b"])
def test_a_result_that_recorded_no_shift_length_shows_not_recorded_in_the_csv(tmp_path, era):
    c = old_store(tmp_path, era)
    for lang in ("en", "es"):
        got = c.get(f"/api/results/1/export/csv?lang={lang}").content.decode("utf-8-sig")
        rows = {row[1]: row for row in csv.reader(io.StringIO(got)) if len(row) > 1}
        for name in (SHIFT_ROWS[lang][0], SHIFT_ROWS[lang][1], SHIFT_ROWS[lang][3], SHIFT_ROWS[lang][4]):
            assert NOT_RECORDED[lang] in rows[name], (lang, name, rows[name])
        assert not any(a in got for a in ASSUMED)


@pytest.mark.parametrize("era", ["f12c198", "7f48436", "6e3216b"])
def test_a_result_that_recorded_no_shift_length_shows_not_recorded_in_the_xlsx(tmp_path, era):
    c = old_store(tmp_path, era)
    for lang in ("en", "es"):
        book = load_workbook(io.BytesIO(c.get(f"/api/results/1/export/xlsx?lang={lang}").content))
        cells = [str(cell.value) for ws in book.worksheets for row in ws.iter_rows() for cell in row if cell.value]
        assert not any(a in v for v in cells for a in ASSUMED)
        # No cell refers to a shift length the workbook does not have
        assert not any("shift_h" in v or "pieces_shift" in v or "shifts_order" in v for v in cells)
        # The results table's rows and the math sheet's line
        rows = [[str(cell.value or "") for cell in row] for ws in book.worksheets for row in ws.iter_rows()]
        for name in (SHIFT_ROWS[lang][0], SHIFT_ROWS[lang][1], SHIFT_ROWS[lang][3], SHIFT_ROWS[lang][4]):
            found = [row for row in rows if name in row]
            assert found and all(NOT_RECORDED[lang] in row for row in found), (lang, name, found)
        # The rate's sentence (a live formula on the per-hour cell) says the shift was not recorded
        sentences = [v for v in cells if ("Per head:" if lang == "en" else "Por cabeza:") in v]
        assert sentences and all(NOT_RECORDED[lang] in v for v in sentences), (lang, sentences)


@pytest.mark.parametrize("era", ["f12c198", "7f48436", "6e3216b"])
def test_a_result_that_recorded_no_shift_length_shows_not_recorded_in_the_pdf(tmp_path, era):
    c = old_store(tmp_path, era)
    words = {"en": ["Shift length not recorded", "Per head:", "a shift: not recorded", "Shifts: not recorded",
                    "shifts: not recorded", "a shift per head: not recorded",
                    "Shift length: not recorded, so the pieces per shift and the shifts for the order are not "
                    "recorded"],
             "es": ["Duración del turno no registrado", "Por cabeza:", "por turno: no registrado",
                    "Turnos: no registrado", "turnos: no registrado", "por turno por cabeza: no registrado",
                    "Duración del turno: no registrado, así que las piezas por turno y los turnos para la orden no "
                    "están registrados"]}
    for lang in ("en", "es"):
        text = _flat(pdf_text(c.get(f"/api/results/1/export/pdf?lang={lang}").content))
        for phrase in words[lang]:
            assert phrase in text, (lang, phrase)
        assert not any(a in text for a in ASSUMED)
        assert " h shift" not in text and "turno de 8 h" not in text and "shift of 8 h" not in text


def test_a_result_that_recorded_its_shift_length_keeps_its_per_shift_figures(tmp_path):
    c = old_store(tmp_path, "7c41f6a")
    view = c.get("/api/results/1?lang=en&units=us").json()
    rate = view["output"]["rate"]
    assert rate["shift_hours"] == 8 and rate["per_head_shift"] == pytest.approx(rate["per_head_hour"] * 8)
    rows = {row[1]: row for row in view["shown"]["rows"]}
    assert "not recorded" not in rows["Shift length"] and "8.0" in rows["Shift length"]
    rate_step = next(step for step in view["math"] if step["key"] == "rate")
    assert rate_step["note"] == "" and "head_pieces_shift" in [f["code"] for f in rate_step["formulas"]]
    assert "did not record a shift length" not in c.get("/api/results/1/export/csv?lang=en").text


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


# ---------------------------------------------------- the picture seed's one-time upgrade (owner, D5, Dec 23)

# The two entries the Dec 21 seed shipped before dfb6d80 (git show 185894c:backend/app/seed/settings.json).
DEC_21_SATIN = {"group": "picture", "value": 60, "unit": "stitches per cm", "kind": "number", "min": 1,
                "source": "estimated", "estimated": True, "note": "published high"}
DEC_21_BLEND = {"group": "picture", "value": 50, "unit": "%", "kind": "number", "min": 0, "max": 90,
                "source": "estimated", "estimated": True, "note": "estimate; no free source"}


def dec_21_store(tmp_path: Path, satin: dict | None = None, blend: dict | None = None) -> tuple[TestClient, Path]:
    """The Dec 21 fixture, started by today's app, with the blend that seed shipped (the fixture's commit predates the
    blend setting) and the satin and blend given."""
    rows = json.loads((FIXTURES / "7c41f6a.json").read_text(encoding="utf-8"))
    settings = rows["settings_versions"][0]["settings"]
    settings["picture_satin_high"] = satin or dict(DEC_21_SATIN)
    settings["picture_blend_percent"] = blend or dict(DEC_21_BLEND)
    return old_store(tmp_path, "edited", rows), tmp_path / "edited.sqlite"


def start(path: Path) -> list[tuple[int, str]]:
    """Start the app's store on the file again, as the next launch does, and list its versions and notes."""
    with store.make_sessionmaker(f"sqlite:///{path}")() as db:
        return [(v.version, v.note) for v in db.query(store.SettingsVersion).order_by(store.SettingsVersion.version)]


def type_setting(path: Path, name: str, value) -> int:
    """Save `value` for `name` as a person does: a new version, not the app's own."""
    with store.make_sessionmaker(f"sqlite:///{path}")() as db:
        current = store.latest_settings(db)
        settings = {**current.settings, name: {**current.settings[name], "value": value, "source": "entered"}}
        db.add(store.SettingsVersion(version=current.version + 1, settings=settings, lists=current.lists,
                                     saved_by="solo", note=""))
        db.commit()
        return current.version + 1


def latest(path: Path) -> dict:
    with store.make_sessionmaker(f"sqlite:///{path}")() as db:
        return store.latest_settings(db).settings


UPGRADE = "code:upgrade_picture_seed"


def test_the_dec_21_seeds_satin_and_blend_ceiling_take_todays_seed_once(tmp_path):
    from app.defaults import seed_settings
    c, path = dec_21_store(tmp_path)
    s = c.get("/api/settings").json()["settings"]
    # The satin takes today's seed entry (90 and its note); the blend keeps its value and takes today's ceiling of 80
    assert s["picture_satin_high"] == seed_settings()["picture_satin_high"]
    assert s["picture_blend_percent"] == {**DEC_21_BLEND, "max": 80}
    # One version the app made, read as a code in each language; the running speed's upgrade (Jan 1) comes after it
    versions = c.get("/api/settings/versions").json()
    assert versions[1]["saved_by_code"] == "upgrade" and versions[1]["note_code"] == "upgrade_picture_seed"
    assert versions[0]["note_code"] == "upgrade_running_speed"
    # No other stored value changed
    with store.make_sessionmaker(f"sqlite:///{path}")() as db:
        _, last, before = db.query(store.SettingsVersion).order_by(store.SettingsVersion.version.desc()).limit(3)
        assert last.by_app is True
        assert {k for k in last.settings if last.settings[k] != before.settings.get(k)} == {
            "picture_satin_high", "picture_blend_percent"}
        assert last.lists == before.lists
    # A second start adds no version
    first = start(path)
    assert [n for _, n in first].count(UPGRADE) == 1
    assert start(path) == first


def test_after_the_upgrade_a_picture_estimate_matches_todays_seed(tmp_path):
    from PIL import Image, ImageDraw
    from app import picture as reader
    image = Image.new("RGBA", (200, 100), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    d.rectangle([10, 10, 109, 69], fill=(200, 0, 0))
    d.rectangle([140, 10, 149, 89], fill=(0, 150, 0))
    d.rectangle([120, 10, 121, 99], fill=(0, 0, 200))
    png = io.BytesIO()
    image.save(png, "PNG")
    job = {"stitches": 1, "colors": 1, "quantity": 50,
           "picture": {**reader.read_picture(png.getvalue(), "made-up.png"), "size_side": "width", "size_mm": 70}}
    (tmp_path / "old").mkdir()
    c, _ = dec_21_store(tmp_path / "old")
    site = tmp_path / "dist"
    site.mkdir()
    (site / "index.html").write_text("<!doctype html><title>the page</title>")
    today = TestClient(create_app(site, f"sqlite:///{tmp_path / 'today.sqlite'}"), base_url="http://127.0.0.1:8712",
                       client=("127.0.0.1", 50000), headers={"Origin": "http://127.0.0.1:8712"})
    upgraded, fresh = (x.post("/api/calculate", json={"inputs": job}) for x in (c, today))
    assert upgraded.status_code == 200 and fresh.status_code == 200, (upgraded.text, fresh.text)
    # The known answer worked by hand from today's seed (SPEC): 1,969 to 5,292 stitches
    assert upgraded.json()["output"]["picture"] == fresh.json()["output"]["picture"]
    assert upgraded.json()["output"]["picture"]["high"] == 5292


def test_a_satin_density_a_person_typed_stays(tmp_path):
    c, path = dec_21_store(tmp_path, satin={**DEC_21_SATIN, "value": 75, "source": "entered"})
    s = c.get("/api/settings").json()["settings"]
    assert s["picture_satin_high"]["value"] == 75 and s["picture_satin_high"]["note"] == "published high"
    # The blend's ceiling still moves, in the one version
    assert s["picture_blend_percent"]["max"] == 80
    assert [n for _, n in start(path)].count(UPGRADE) == 1


def test_a_blend_above_80_keeps_its_whole_entry_and_a_store_where_nothing_matches_gets_no_version(tmp_path):
    blend = {**DEC_21_BLEND, "value": 85}
    c, path = dec_21_store(tmp_path, satin={**DEC_21_SATIN, "value": 75}, blend=blend)
    s = c.get("/api/settings").json()["settings"]
    assert s["picture_blend_percent"] == blend
    assert s["picture_satin_high"]["value"] == 75
    assert UPGRADE not in [n for _, n in start(path)]


def test_a_store_with_todays_values_gets_no_version_and_a_60_typed_later_stays(tmp_path):
    # Today's seed: nothing to move, no version
    path = tmp_path / "today.sqlite"
    assert [n for _, n in start(path)] == ["code:seed"]
    # A person types the published 60 on a store that began at 90: it stays on the next start
    type_setting(path, "picture_satin_high", 60)
    assert [n for _, n in start(path)] == ["code:seed", ""]
    assert latest(path)["picture_satin_high"]["value"] == 60
    # On a Dec 21 store, a 60 typed after the upgrade stays too: the upgrade runs once
    (tmp_path / "dec21").mkdir()
    _, old = dec_21_store(tmp_path / "dec21")
    typed = type_setting(old, "picture_satin_high", 60)
    assert start(old)[-1] == (typed, "")
    assert latest(old)["picture_satin_high"]["value"] == 60


def person_saves(rows: dict, **entries: dict) -> None:
    """Add to the fixture's rows one settings version a person saved before today's app first starts on the store,
    with each named setting's entry updated as given."""
    versions = rows["settings_versions"]
    last = versions[-1]
    settings = json.loads(json.dumps(last["settings"]))
    for name, change in entries.items():
        settings[name] = {**settings[name], **change}
    versions.append({**last, "version": last["version"] + 1, "settings": settings, "saved_by": "solo", "note": "",
                     "saved_at": last["saved_at"]})


def dec_21_rows(blend: dict | None = None) -> dict:
    rows = json.loads((FIXTURES / "7c41f6a.json").read_text(encoding="utf-8"))
    settings = rows["settings_versions"][0]["settings"]
    settings["picture_satin_high"] = dict(DEC_21_SATIN)
    settings["picture_blend_percent"] = blend or dict(DEC_21_BLEND)
    return rows


@pytest.mark.parametrize("kept", [{"source": "measured", "estimated": False}, {"note": PERSONS_NOTE},
                                  {"source": "measured", "estimated": False, "note": PERSONS_NOTE}],
                         ids=["marked-measured", "noted", "marked-and-noted"])
def test_a_60_a_person_kept_but_marked_or_noted_stays(tmp_path, kept):
    # Case (a) of the review: the value is still 60, but a person saved it as their own
    rows = dec_21_rows()
    person_saves(rows, picture_satin_high=kept)
    c = old_store(tmp_path, "edited", rows)
    satin = c.get("/api/settings").json()["settings"]["picture_satin_high"]
    assert satin == {**DEC_21_SATIN, **kept}
    # The blend's ceiling still moves, in the one version the app saves
    assert c.get("/api/settings").json()["settings"]["picture_blend_percent"]["max"] == 80
    assert [n for _, n in start(tmp_path / "edited.sqlite")].count(UPGRADE) == 1


def test_a_60_a_person_changed_and_changed_back_before_the_upgrade_stays(tmp_path):
    # Case (b): 60, then 70, then 60 again, all before today's app first started; the last entry is the seed's exactly
    rows = dec_21_rows()
    person_saves(rows, picture_satin_high={"value": 70, "source": "entered", "estimated": False})
    person_saves(rows, picture_satin_high={k: DEC_21_SATIN[k] for k in ("value", "source", "estimated", "note")})
    assert rows["settings_versions"][-1]["settings"]["picture_satin_high"] == DEC_21_SATIN
    c = old_store(tmp_path, "edited", rows)
    assert c.get("/api/settings").json()["settings"]["picture_satin_high"] == DEC_21_SATIN
    path = tmp_path / "edited.sqlite"
    assert latest(path)["picture_satin_high"] == DEC_21_SATIN
    assert latest(path)["picture_blend_percent"]["max"] == 80


def test_a_60_typed_later_on_a_store_where_nothing_matched_stays_at_the_next_start(tmp_path):
    # Case (c): a store from the first Dec 21 seed (no blend yet: it takes today's, ceiling 80) whose satin a person set
    # to 75, so nothing matched at the first start and no version was written; the person then types the published 60
    # back, marked estimated with the seed's note, through the Settings screen
    rows = json.loads((FIXTURES / "7c41f6a.json").read_text(encoding="utf-8"))
    assert "picture_blend_percent" not in rows["settings_versions"][0]["settings"]
    person_saves(rows, picture_satin_high={"value": 75, "source": "entered", "estimated": False})
    c = old_store(tmp_path, "edited", rows)
    path = tmp_path / "edited.sqlite"
    assert UPGRADE not in [n for _, n in start(path)]
    saved = c.put("/api/settings", json={"settings": {"picture_satin_high": 60},
                                         "sources": {"picture_satin_high": "estimated"},
                                         "notes": {"picture_satin_high": "published high"}})
    assert saved.status_code == 200 and saved.json()["changed"] is True, saved.text
    assert latest(path)["picture_satin_high"] == DEC_21_SATIN
    assert UPGRADE not in [n for _, n in start(path)]
    assert latest(path)["picture_satin_high"] == DEC_21_SATIN


def test_a_blend_a_person_types_later_is_never_moved(tmp_path):
    # The blend's side of case (c): nothing matched at the first start (the person's satin of 75, a blend of 85 under
    # the old ceiling of 90). A value the person types later is never moved; the ceiling, which no one can type,
    # takes today's 80 at the first start that finds the value at 80 or less, in the one version the app saves.
    rows = dec_21_rows(blend={**DEC_21_BLEND, "value": 85})
    person_saves(rows, picture_satin_high={"value": 75, "source": "entered", "estimated": False})
    c = old_store(tmp_path, "edited", rows)
    path = tmp_path / "edited.sqlite"
    assert UPGRADE not in [n for _, n in start(path)]
    saved = c.put("/api/settings", json={"settings": {"picture_blend_percent": 70}})
    assert saved.status_code == 200 and saved.json()["changed"] is True, saved.text
    assert [n for _, n in start(path)].count(UPGRADE) == 1
    blend = latest(path)["picture_blend_percent"]
    assert (blend["value"], blend["max"], blend["source"]) == (70, 80, "entered")
    assert latest(path)["picture_satin_high"]["value"] == 75
    assert [n for _, n in start(path)].count(UPGRADE) == 1


def test_a_store_saved_before_the_running_speed_gets_it_and_the_setup_once_and_nothing_else(tmp_path):
    """Audit Jan 1 (owner: 75%, 15 min): a store from before the two settings gets both from the seed, in one version
    the app saves, once; every other value stays as stored."""
    from app.defaults import seed_settings
    c, path = dec_21_store(tmp_path)
    s = c.get("/api/settings").json()["settings"]
    assert s["running_speed_percent"] == seed_settings()["running_speed_percent"]
    assert s["running_speed_percent"]["value"] == 75 and s["running_speed_percent"]["estimated"] is True
    assert s["setup_min_per_order"] == seed_settings()["setup_min_per_order"]
    with store.make_sessionmaker(f"sqlite:///{path}")() as db:
        last, before = db.query(store.SettingsVersion).order_by(store.SettingsVersion.version.desc()).limit(2)
        assert last.by_app is True and last.note == "code:upgrade_running_speed"
        assert set(last.settings) - set(before.settings) == {"running_speed_percent", "setup_min_per_order"}
        assert all(last.settings[k] == before.settings[k] for k in before.settings)
        assert last.lists == before.lists
    first = start(path)
    assert [n for _, n in first].count("code:upgrade_running_speed") == 1
    assert start(path) == first


def test_a_result_saved_before_the_running_speed_keeps_its_set_speed_and_no_setup(tmp_path):
    # Saved Dec 20 at 800 spm with no setup: its math, PDF and hand-off show what it recorded, never today's 75% or
    # 15 min (Jan 1)
    c = old_store(tmp_path, "6e3216b")
    view = c.get("/api/results/1?lang=en&units=us").json()
    codes = {f["code"]: f for s in view["math"] for f in s["formulas"]}
    assert "running_spm" not in codes and "setup_min" not in codes and "cycle_stitches" not in codes
    assert codes["sew_min"]["exact"] == pytest.approx(12.5, abs=1e-9)
    assert view["output"]["machine"]["cycle_min"] == pytest.approx(13.6666666, abs=1e-6)
    text = pdf_text(c.get("/api/results/1/export/pdf?lang=en").content).replace("\n", " ")
    assert "Sewing runs at 800 stitches a minute." in text and "an average of" not in text
    assert "Average running speed" not in text and "Setup per order" not in text
    work = c.get("/api/results/1/export/json?purpose=crp").json()
    assert "Set up" not in json.dumps(work)
