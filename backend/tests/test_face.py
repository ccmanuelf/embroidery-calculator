"""The embroidery floor's own answers (owner, Dec 20): the rate per hour and per shift, per head, per operator and for
the whole job; the time to finish in hours, shifts and weeks; the people needed, how long a head waits for its
operator, and, with a due date, whether the order fits and the heads and people that would finish it by then.

Known answers are worked by hand from the seed defaults (8 h shift, 2.5 min handling, 4 heads per operator, 46 h a
week for plan year 2027, 75% average running speed, 15 min setup per order), the SPEC's S7 case and its worked example.
"""
from datetime import date, timedelta

import pytest

from app import calc
from app.defaults import default_values, seed_lists

SMALL_LOGO = {"stitches": 2000, "colors": 3, "quantity": 1000, "machine_id": "machine-1"}
EXAMPLE = {"stitches": 10000, "colors": 5, "trims": 6, "quantity": 1500, "machine_id": "machine-2"}
TODAY = date(2027, 1, 4)


def run(inputs, today=TODAY, **settings):
    values = default_values()
    values.update(settings)
    return calc.calculate(inputs, values, seed_lists(), today=today)


def test_the_s7_case_rates_48_a_head_and_192_an_operator_in_a_shift():
    rt = run(SMALL_LOGO)["rate"]
    assert rt["shift_hours"] == 8
    # 10 min a head: 6 an hour, 48 in 8 h; the operator's 4 heads: 24 an hour, 192 a shift; the job is the one head
    assert rt["per_head_hour"] == pytest.approx(6, abs=1e-9)
    assert rt["per_head_shift"] == pytest.approx(48, abs=1e-9)
    assert rt["per_operator_hour"] == pytest.approx(24, abs=1e-9)
    assert rt["per_operator_shift"] == pytest.approx(192, abs=1e-9)
    assert rt["per_job_hour"] == pytest.approx(6, abs=1e-9)
    assert rt["per_job_shift"] == pytest.approx(48, abs=1e-9)
    # 1,000 pieces x 10 min + 15 min setup = 10,015 min = 166.92 h = 20.86 shifts of 8 h
    assert rt["shifts_for_order"] == pytest.approx(10015 / 60 / 8, abs=1e-9)


def test_six_heads_per_operator_rate_32_a_head_and_still_192_an_operator():
    rt = run({**SMALL_LOGO, "heads_per_operator": "6"})["rate"]
    assert rt["per_head_shift"] == pytest.approx(32, abs=1e-9)
    assert rt["per_operator_shift"] == pytest.approx(192, abs=1e-9)


def test_the_worked_example_rates_its_heads_at_the_machines_pace():
    out = run(EXAMPLE)
    rt = out["rate"]
    # the machine limits: 17.833 min a head, 3.36 an hour, 26.92 a shift; 6 heads: 20.19 an hour (the known answer)
    assert rt["per_head_hour"] == pytest.approx(60 / (17 + 5 / 6), abs=1e-9)
    assert rt["per_head_shift"] == pytest.approx(480 / (17 + 5 / 6), abs=1e-9)
    assert rt["per_job_hour"] == pytest.approx(out["capacity"]["pieces_per_machine_hour"], abs=1e-12)
    assert round(rt["per_job_hour"], 1) == 20.2
    # 4 heads at the machine's pace: 4 x 3.36 = 13.46 an hour
    assert rt["per_operator_hour"] == pytest.approx(4 * 60 / (17 + 5 / 6), abs=1e-9)


def test_a_longer_shift_changes_only_the_per_shift_numbers():
    base, long = run(SMALL_LOGO), run(SMALL_LOGO, shift_hours=10)
    assert long["rate"]["per_head_shift"] == pytest.approx(60, abs=1e-9)
    assert long["rate"]["shifts_for_order"] == pytest.approx(base["rate"]["shifts_for_order"] * 0.8, abs=1e-9)
    for key in ("machine", "capacity", "operator", "head_comparison"):
        assert long[key] == base[key], key


def test_the_operator_model_off_has_no_operator_rate():
    rt = run(SMALL_LOGO, operator_model_on=False)["rate"]
    assert rt["per_operator_hour"] is None and rt["per_operator_shift"] is None
    # 3.7667 min a head on one head
    assert rt["per_head_hour"] == pytest.approx(60 / (2000 / 600 + 26 / 60), abs=1e-9)


def test_a_head_waits_for_its_operator_only_when_the_operator_sets_the_pace():
    small = run(SMALL_LOGO)["operator"]
    # 10 min the operator's round against 6.0667 min the head's own: it waits 3.9333 min a piece
    assert small["head_wait_min"] == pytest.approx(10 - (2000 / 600 + 14 / 60 + 2.5), abs=1e-9)
    assert run(EXAMPLE)["operator"]["head_wait_min"] == 0


def test_a_due_date_says_whether_the_order_fits_and_what_would_finish_it():
    # 1,000 pieces at 10 min a head on one head + 15 min setup: 166.92 machine hours. 14 days = 92 machine hours: short
    due = run({**SMALL_LOGO, "due_date": (TODAY + timedelta(days=14)).isoformat()})["due"]
    assert due["days_left"] == 14 and due["weeks_left"] == pytest.approx(2)
    assert due["hours_available"] == pytest.approx(92, abs=1e-9)
    assert due["hours_spare"] == pytest.approx(92 - 10015 / 60, abs=1e-9)
    assert due["fits"] is False
    # heads to finish by then: 10 min x 1,000 / (92 h x 60 − 15 min setup) = 1.82 heads, so 2; at 4 heads an
    # operator: 1 person
    assert due["heads_needed_exact"] == pytest.approx(10000 / (92 * 60 - 15), abs=1e-9)
    assert due["heads_needed"] == 2
    assert due["operators_needed_exact"] == pytest.approx(0.5) and due["people_needed"] == 1
    # four weeks: 184 h, the order fits with 17.08 h to spare, on the one head it has
    later = run({**SMALL_LOGO, "due_date": (TODAY + timedelta(days=28)).isoformat()})["due"]
    assert later["fits"] is True and later["hours_spare"] == pytest.approx(184 - 10015 / 60, abs=1e-9)
    assert later["heads_needed"] == 1


def test_a_due_date_with_the_operator_model_off_counts_heads_only():
    due = run({**SMALL_LOGO, "due_date": (TODAY + timedelta(days=7)).isoformat()}, operator_model_on=False)["due"]
    # 3.7667 min a head x 1,000 = 62.78 h against 46 h: 1.37 heads, so 2; no people without the operator model
    assert due["heads_needed"] == 2 and due["people_needed"] is None and due["operators_needed_exact"] is None


def test_no_due_date_leaves_the_due_answer_out():
    out = run(SMALL_LOGO)
    assert out["due"] is None and out["inputs_used"]["due_date"] is None
    assert "due_date" not in out["defaults_used"]


@pytest.mark.parametrize("value, code", [
    (TODAY.isoformat(), "due_after_today"),
    ((TODAY - timedelta(days=1)).isoformat(), "due_after_today"),
    ("2027-02-30", "not_a_date"),
    ("next week", "not_a_date"),
    (20270115, "not_a_date"),
    ((TODAY + timedelta(days=calc.MAX_DUE_DAYS + 1)).isoformat(), "due_too_far"),
])
def test_a_due_date_must_be_a_date_after_today(value, code):
    with pytest.raises(calc.InputError) as err:
        run({**SMALL_LOGO, "due_date": value})
    assert err.value.code == code and err.value.field == "due_date"


def test_a_result_saved_before_the_rate_existed_gets_it_from_its_own_numbers():
    out = run(SMALL_LOGO)
    old = {k: v for k, v in out.items() if k not in ("rate", "due")}
    # with the shift length its settings carry
    assert calc.with_face(old, {"shift_hours": 8})["rate"] == pytest.approx(out["rate"])
    assert calc.with_face(old, {"shift_hours": 8})["due"] is None
    assert calc.with_face(old, {"shift_hours": 12})["rate"]["per_head_shift"] == pytest.approx(72, abs=1e-9)
    # saved before the shift length existed: the per-hour figures, and no shift length or per-shift figure (D6)
    filled = calc.with_face(old, {})["rate"]
    shifts = ("shift_hours", "per_head_shift", "per_operator_shift", "per_job_shift", "shifts_for_order")
    assert {k: filled[k] for k in shifts} == dict.fromkeys(shifts)
    assert {k: v for k, v in filled.items() if k not in shifts} == pytest.approx(
        {k: v for k, v in out["rate"].items() if k not in shifts})
    assert calc.with_face(out, {"shift_hours": 12}) is out


# ------------------------------------------------------------------ the hands-on check's findings (Dec 20)

@pytest.fixture
def saved_result(app):
    """Run a job through the app and return the exports module with the saved result's view, as the exports use it."""
    from app import exports
    from test_api import local
    client = local(app)

    def make(inputs):
        view = client.post("/api/calculate", json={"inputs": inputs}).json()
        return exports, client.get(f"/api/results/{view['id']}?lang=en&units=us").json()
    return make


def test_the_due_date_chart_names_each_bar_for_what_it_is(saved_result):
    exports, view = saved_result({**SMALL_LOGO, "due_date": (date.today() + timedelta(days=14)).isoformat()})
    time = next(s for s in exports.pdf_report(view, "en", "us").sections if s.key == "time")
    split = time.visuals[0]
    labels = [label for label, *_ in split.parts]
    assert labels[0].startswith("Machine hours to ") and labels[1] == "Short"
    assert split.parts[0][2] == "92.00 h" and split.breakdown == [("The order needs", "166.92 h")]
    # The tick bar measures the order against the hours to the due date, and says so; amber marks the shortfall
    assert time.answer.ticks == (pytest.approx(166.9167, abs=1e-3), 92.0, True)
    assert any(line.startswith("The bar: the order's 166.92 h against the 92.00 machine hours to") for line in time.answer.lines)
    # The heads and people that would finish by then sit beside the due line
    assert any(line.startswith("To finish by") and "2 heads of this kind and 1 person" in line for line in time.answer.lines)


def test_with_no_due_date_the_bar_is_a_week_yardstick_not_a_warning(saved_result):
    exports, view = saved_result(SMALL_LOGO)
    time = next(s for s in exports.pdf_report(view, "en", "us").sections if s.key == "time")
    assert time.visuals == []
    assert time.answer.ticks[2] is False
    assert any(line.startswith("The bar: the order's 166.92 h against one week, 46.0 machine hours on Machine 1, 1 head")
               for line in time.answer.lines)


def test_rates_sit_in_the_per_period_column_not_under_per_piece(saved_result):
    exports, view = saved_result(EXAMPLE)
    columns = exports.screen_tables(view, "en", "us")["columns"]
    assert columns[2:] == ["Per piece", "Per order", "Per period", "Unit"]
    rows = {r[1]: r for r in exports.table_rows(view, "en", "us")}
    for item in ("Pieces per week", "Pieces per machine hour", "Pieces per shift, per head", "Pieces per operator per week"):
        assert rows[item][2] == "" and rows[item][4] != "", item


def test_spanish_and_singular_wording_for_one_head(saved_result):
    exports, view = saved_result({**SMALL_LOGO, "due_date": (date.today() + timedelta(days=14)).isoformat()})
    layout = exports.pdf_report(view, "es", "us")
    text = " ".join([layout.meta] + [line for s in layout.sections if s.answer for line in s.answer.lines]
                    + [v.caption for s in layout.sections for v in s.visuals])
    assert "Calculado en esta computadora" in text and "Corrido" not in text
    assert "la de aquí" in text and "las 1 de aquí" not in text
    assert "Para tenerla lista para el" in text and "terminar al" not in text
    assert "sus 1 cabezas" not in text and "1 a 1 cabezas" not in text
    english = exports.pdf_report(view, "en", "us")
    words = " ".join(v.caption for s in english.sections for v in s.visuals)
    assert "1 heads" not in words and "1 to 1" not in words


def test_a_math_line_wraps_between_words_never_inside_one():
    """fpdf's own wrap cut a word that started a new run near the edge ("(Minut" / "es per hour)"): each word is now
    written whole, so no write call wraps by itself, and every line break comes before a word."""
    import re
    from app import report_kit as K
    draw = K._Draw(K.Report("App", "T", "m", K.Words(*["x"] * 15), [], [], [], []))
    draw.pdf.add_page()
    writes: list[tuple[float, float, str]] = []
    write = draw.pdf.write

    def recorded(h, text, *a, **k):
        before = draw.pdf.get_y()
        result = write(h, text, *a, **k)
        writes.append((before, draw.pdf.get_y(), text))
        return result
    draw.pdf.write = recorded
    formula = "((Desperdicio de hilo de bobina (%)) ÷ (Por ciento)) × ((Uno) + ((Minutes per hour)))  " * 6
    pieces = [p for p in re.split(r"(\(+|\)+|\s[÷×+]\s)", formula) if p]
    draw.runs([{"type": "name" if p[0].isalpha() else "text", "text": p} for p in pieces], 9, "B", "777777",
              "111111", 4.2)
    assert len({y for y, _, _ in writes}) > 3                     # the line did wrap, several times
    assert [text for before, after, text in writes if after != before] == []


# ------------------------------------------------------------------ the retest's findings (Dec 20, late)

@pytest.mark.parametrize("days, first, second", [(14, "Machine hours to the due date", "Short"),
                                                 (120, "The order needs", "To spare")])
def test_the_spreadsheet_due_chart_labels_say_what_each_bar_is(app, tmp_path, days, first, second):
    from openpyxl import load_workbook
    from test_api import local
    c = local(app)
    due = (date.today() + timedelta(days=days)).isoformat()
    view = c.post("/api/calculate", json={"inputs": {**SMALL_LOGO, "due_date": due}}).json()
    path = tmp_path / "r.xlsx"
    path.write_bytes(c.get(f"/api/results/{view['id']}/export/xlsx?lang=en&units=us").content)
    sheet = load_workbook(path, data_only=True)["Time to finish"]
    labels = [row[1] for row in sheet.iter_rows(values_only=True) if len(row) > 3 and isinstance(row[3], float)]
    assert labels[-2:] == [first, second]
    assert not any(isinstance(v, str) and " / " in v for row in sheet.iter_rows(values_only=True) for v in row)


def test_a_result_of_one_reads_in_the_singular():
    from app import mathview as mv
    one = mv.Formula("cuts", "Cortes por prenda", mv._leaf(mv.Q("c", "c", 1.0, 0)), 0, "cortes", 1.0)
    two = mv.Formula("cuts", "Cuts per garment", mv._leaf(mv.Q("c", "c", 2.0, 0)), 0, "cut pieces", 2.0)
    assert (one.unit, two.unit) == ("corte", "cut pieces")


def test_the_settings_table_shows_words_not_raw_values(saved_result):
    exports, view = saved_result(SMALL_LOGO)
    for lang in ("en", "es"):
        shown = {row[1] for row in exports.settings_rows(view, lang)}
        assert not shown & {"true", "false", "sheet", "roll", "lb", "each"}, lang
    es = {row[0]: row[1] for row in exports.settings_rows(view, "es")}
    assert "hojas precortadas" in es.values() and "sí" in es.values() and "no" in es.values()


def test_a_pdf_table_header_is_never_cut_inside_a_word(saved_result):
    from pdftext import pdf_text
    exports, view = saved_result({**EXAMPLE, "compare_heads": 24})
    lines = pdf_text(exports.to_pdf(view, "es", "us")).split("\n")
    assert "Cabezas" in [line.strip() for line in lines]
    assert not any(line.strip() in ("Cabez", "as", "precortad") for line in lines)
