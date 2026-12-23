"""What the app stores in English reads in the reader's language, and every number shows by one rule (sweep, Dec 23).

Stored codes (a settings version's author and note, an unnamed result), the warnings' fields, the shipped names on the
lists and the run's time are read for the screen and the reports; nothing stored is renamed, and no figure changes.
"""

import csv
import importlib
import io
import pkgutil
import re
from datetime import datetime

import app
from app import exports, labels, mathview
from app.defaults import seed_lists, seed_settings
from test_api import JOB, local


def test_every_shipped_note_and_unit_has_its_spanish():
    for name, meta in seed_settings().items():
        if meta.get("note"):
            assert meta["note"] in labels.NOTE_WORDS["es"], name
        unit = meta.get("unit")
        assert unit in labels.UNIT_WORDS["es"] or unit in ("", "%", "h", "in", "m", "min", "mm", "s", "tex", "yd",
                                                             "oz/yd²"), name


def test_every_shipped_list_name_reads_in_spanish_and_a_typed_one_stays():
    lists = seed_lists()
    for row in [*lists["thread_items"], *lists["machines"], *lists["hoops"], *lists["bobbins"]]:
        assert row["name"] in labels.LIST_WORDS["es"], row["name"]
    assert labels.list_name("Polyester", "es") == "Poliéster"
    assert labels.list_name("Machine 9", "es") == "Machine 9"  # not shipped, so as typed
    assert labels.list_name("Machine 2", "en") == "Machine 2"


def test_the_spanish_page_and_reports_name_shipped_list_rows_in_spanish_and_the_handoff_keeps_them(app):
    c = local(app)
    view = c.post("/api/calculate?lang=es", json={"inputs": JOB}).json()
    rows = [r[1] for r in view["shown"]["rows"]]
    assert any(r.startswith("Hilo de aguja: Hilo de bordado 1") for r in rows)
    assert any("Máquina 2" in r for r in rows) and not any("Machine 2" in r for r in rows)
    pdf = c.get(f"/api/results/{view['id']}/export/pdf?lang=es").content
    from pdftext import pdf_text
    assert "Machine 2" not in pdf_text(pdf) and "Máquina 2" in pdf_text(pdf)
    handoff = c.get(f"/api/results/{view['id']}/export/json?purpose=crp").json()
    assert handoff["work_lines"][0]["resource"] == "Machine 2"


def test_a_warning_names_its_field_in_words_and_a_count_of_one_in_the_singular(app):
    c = local(app)
    inputs = {**JOB, "layers": 5, "colors": 2, "stitches_per_color": [{"stitches": 10000, "thread_item_id": "thread-1"}]}
    view = c.post("/api/calculate?lang=es", json={"inputs": inputs}).json()
    warnings = dict(view["shown"]["warnings"])
    assert "Capas de entretela" in warnings and "Puntadas por color" in warnings
    assert "1 fila de color para 2 colores." in warnings.values()
    assert not any(code in warnings for code in ("layers", "stitches_per_color"))
    english = dict(c.get(f"/api/results/{view['id']}?lang=en").json()["shown"]["warnings"])
    assert "1 color row for 2 colors." in english.values()


def test_times_carry_their_offset_and_the_reports_print_them_with_their_zone(app):
    c = local(app)
    view = c.post("/api/calculate", json={"inputs": JOB}).json()
    again = c.get(f"/api/results/{view['id']}").json()
    assert again["run_at"].endswith("+00:00") and datetime.fromisoformat(again["run_at"]).tzinfo is not None
    assert c.get("/api/results").json()[0]["run_at"].endswith("+00:00")
    assert all(v["saved_at"].endswith("+00:00") for v in c.get("/api/settings/versions").json())
    rows = list(csv.reader(io.StringIO(c.get(f"/api/results/{view['id']}/export/csv").content.decode("utf-8-sig"))))
    at = next(r[1] for r in rows if r[0] == "Run at")
    assert at == exports.local_time(again["run_at"]) and " UTC" in at
    # Solo mode's one user reads as this computer, not as "solo"
    assert ["Run by", "this computer"] in rows


def test_the_reports_print_a_time_in_this_computers_zone_with_its_offset(monkeypatch):
    # A fixed zone that is not UTC, so the test does not check the conversion against itself: 16:05 UTC on Dec 22 is
    # 10:05 in Matamoros (UTC-06:00, no daylight time in December) and 01:05 the next day in Tokyo.
    import time
    try:
        monkeypatch.setenv("TZ", "America/Matamoros")
        time.tzset()
        assert exports.local_time("2026-12-22T16:05:00+00:00") == "2026-12-22 10:05 UTC-06:00"
        # A time stored by an older version without an offset was stored in UTC
        assert exports.local_time("2026-12-22T16:05:00") == "2026-12-22 10:05 UTC-06:00"
        monkeypatch.setenv("TZ", "Asia/Tokyo")
        time.tzset()
        assert exports.local_time("2026-12-22T16:05:00+00:00") == "2026-12-23 01:05 UTC+09:00"
    finally:
        monkeypatch.undo()
        time.tzset()


def test_the_apps_own_settings_versions_read_as_codes(app):
    c = local(app)
    first = c.get("/api/settings/versions").json()[-1]
    assert (first["saved_by"], first["saved_by_code"], first["note"], first["note_code"]) == ("", "seed", "", "seed")


def test_a_setting_value_shows_as_typed_with_thousands_and_no_exponent():
    assert exports.plain(20000) == "20,000"
    assert exports.plain(1_000_000) == "1,000,000"
    assert exports.plain(2.5) == "2.5" and exports.plain(0.1) == "0.1" and exports.plain(27) == "27"


def test_every_shown_number_rounds_half_up_on_the_number_as_written():
    assert exports._num(22.985, 2) == "22.99" and exports._num(1.005, 2) == "1.01" and exports._num(0.125, 2) == "0.13"
    assert mathview.show_number(55 / 8 * (1 - 1e-16), 2) == "6.88"
    assert mathview.show_number(22.985, 2) == "22.99"


def test_parts_shown_add_up_to_the_total_shown():
    # 1.334 + 0.333 = 1.667: rounded alone, 1.33 + 0.33 = 1.66 against 1.67; the part rounded furthest down (1.334,
    # by 0.004) takes the missing hundredth
    parts = exports.shown_parts(1.667, None, [(1.334, None), (0.333, None)])
    assert [p for p, _ in parts] == [1.34, 0.33]
    assert round(sum(p for p, _ in parts), 2) == mathview.rounded(1.667, 2)


def test_a_part_shown_on_its_own_elsewhere_keeps_its_rounding_and_the_other_part_takes_the_gap():
    # 35.7667 + 2.4667 = 38.2333: rounded alone 35.77 + 2.47 = 38.24, one hundredth over 38.23. The parts tie, so the
    # largest remainder alone could take it from either; sewing is the math view's own figure, so stops take it.
    parts = exports.shown_parts(16095 / 450 + 148 / 60, None, [(16095 / 450, None), (148 / 60, None)],
                                keep=frozenset({0}))
    assert [p for p, _ in parts] == [35.77, 2.46]
    # Without a kept part the rule is unchanged
    assert [p for p, _ in exports.shown_parts(1.667, None, [(1.334, None), (0.333, None)])] == [1.34, 0.33]


def test_a_year_setting_is_written_without_a_thousands_separator():
    assert exports.plain(2027, grouping=False) == "2027" and exports.plain(2027) == "2,027"


def test_every_spanish_word_table_the_app_writes_from_names_the_roles_in_spanish():
    # The roles in Spanish, as the page and the other calculators write them (sweep, Dec 23). Every module-level table
    # with a Spanish half, in every module of the app (labels, exports with INPUT_LABELS, mathview, ...), is read.
    def spanish(table):
        texts = []
        def walk(x):
            if isinstance(x, str):
                texts.append(x)
            elif isinstance(x, dict):
                for v in x.values():
                    walk(v)
            elif isinstance(x, (list, tuple)):
                for v in x:
                    walk(v)
        walk(table.get("es", {}))
        return texts

    modules = [importlib.import_module(f"app.{m.name}") for m in pkgutil.iter_modules(app.__path__)]
    tables = {f"{mod.__name__}.{k}": v for mod in modules for k, v in vars(mod).items()
              if isinstance(v, dict) and "es" in v}
    found = [(name, t) for name, table in tables.items() for t in spanish(table)
             if re.search(r"\b(PowerUser|Admin|Creator|Reader)\b", t)]
    assert "app.exports.INPUT_LABELS" in tables and "app.mathview.FN_WORDS" in tables and len(tables) > 20
    assert found == []
    assert labels.WORDS["es"]["cost"] == "Costo (solo Usuario avanzado y Administrador)"
