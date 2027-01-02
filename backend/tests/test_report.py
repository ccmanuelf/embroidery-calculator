"""The PDF and XLSX reports: they lead with the answer, name the defaults, carry the math, and the XLSX math is live."""
import csv
import io
import re
import shutil
import subprocess
from datetime import date, timedelta

import pytest
from openpyxl import load_workbook

from app import mathview
from pdftext import pdf_text
from test_api import JOB, local

SAMPLE = {"stitches": "7340", "colors": "1", "quantity": "2100", "machine_id": "machine-4"}


@pytest.fixture
def saved(app):
    c = local(app)
    view = c.post("/api/calculate", json={"name": "Sample order", "inputs": SAMPLE}).json()
    return c, view


def test_the_pdf_opens_on_a_cover_of_the_floors_answers_in_its_order_each_linking_to_its_section(saved):
    c, view = saved
    lines = pdf_text(c.get(f"/api/results/{view['id']}/export/pdf?lang=en&units=us").content).splitlines()
    cover = lines[:lines.index("Filled with defaults")]
    # The embroidery floor's order (owner, Dec 20): rate, then time, then people, then the logo and order, then what
    # to buy. The sample on 21 heads at 4 heads per operator, at the 75% average running speed (Jan 1): the machine's
    # 12.43 min a cycle is slower than the operator's 10 min, so 4.8 an hour a head; 15 min setup in the order's hours.
    expected = (("Rate", "4.8", "Section 1, page 2"), ("Time to finish", "20.97", "Section 2, page 3"),
                ("People and heads", "6", "Section 3, page 4"), ("Logo and order", "12.43", "Section 4, page 5"),
                ("Materials", "23", "Section 5, page 6"), ("Cost", "230.00", "Section 6, page 7"))
    assert [line for line in cover if line in {label for label, _, _ in expected}] == [e[0] for e in expected]
    for label, value, link in expected:
        assert cover[cover.index(label) + 1] == value
        assert link in cover
    assert "38.6 a shift per head · per operator 19.3 an hour · whole job 101.3 an hour, 810.7 a shift" in cover
    assert "2.62 shifts of 8 h · 0.46 weeks" in cover
    # people needed is a headline answer on the cover, with what limits the pace
    assert "people needed" in cover and "5.25 operators for 21 heads · limited by the machine" in cover
    text = "\n".join(lines)
    assert "Hoop: \nHoop 1" in text and "Trims: \n0" in text


def test_every_section_stands_alone_with_its_question_conditions_answer_and_chart_and_the_math_closes_it(saved):
    c, view = saved
    lines = pdf_text(c.get(f"/api/results/{view['id']}/export/pdf?lang=en&units=us").content).splitlines()
    titles = ("Rate", "Time to finish", "People and heads", "Logo and order", "Materials", "Cost")
    # each section's pages carry its name in the footer, so a printed section still says where it came from
    ends = [max(i for i, line in enumerate(lines) if line == f"Section {n} of 6 · {t} · Sample order")
            for n, t in enumerate(titles, start=1)]
    starts = [lines.index("Made by Manuel Campos for the manufacturing industry · Page 1") + 1] + [e + 2 for e in ends[:-1]]
    math = lines.index("The math behind every number")
    end = lines.index("Appendix: full tables")
    assert ends == sorted(ends) and ends[-1] < math < end
    bounds = list(zip(starts, ends, strict=True))
    for (a, b), title in zip(bounds, titles, strict=True):
        part = lines[a:b]
        assert part[0] == title
        assert "Conditions" in part, title
        # the math is no longer inside a section: it closes the report (owner, Dec 20)
        assert "The math behind it" not in part, title
    assert [lines.count(f"Section {n} of 6 · {t} · Sample order") for n, t in enumerate(titles, start=1)] == [1] * 6
    rate = lines[bounds[0][0]:bounds[0][1]]
    assert "Pieces per hour, per head" in rate and "4.8" in rate
    # pieces an hour, then a shift; per head, per operator, then the whole job
    assert rate.index("Per head: 4.8 an hour · 38.6 a shift of 8 h") < \
        rate.index("Per operator, 4 heads: 19.3 an hour · 154.4 a shift") < \
        rate.index("Whole job, Machine 4 with 21 heads: 101.3 an hour · 810.7 a shift")
    assert "Pieces a shift: per head, per operator, whole job" in rate and "810.7" in rate
    assert "Average running speed (%" in rate and "of set speed)" in rate and "75 %" in rate
    time = lines[bounds[1][0]:bounds[1][1]]
    assert "Machine hours for the order" in time and "20.97" in time
    assert "2.62 shifts of 8 h · 0.46 weeks at 46 h a week" in time
    assert "Setup per order" in time and "15 min" in time
    assert "Machine hours per week" in time and "legal max 2027" in time and "Shift length" in time
    people = lines[bounds[2][0]:bounds[2][1]]
    assert "Pieces a week by number of heads" in people and "4,662" in people
    # 21 heads at 4 heads per operator: 5.25 operators, 6 people, and at 12.43 min a cycle against the operator's
    # 10 the machine sets the pace, so no head waits; a multi-head machine is hooped on spare frames, and it says so
    assert "5.25 operators for 21 heads, 4 heads each" in people
    assert "Limited by the machine · pieces per operator a week: 887.9" in people
    assert not any(line.startswith("Each head waits") for line in people)
    assert "Hooped on spare frames while the heads sew: the machine stops only for the frame change" in people
    cycle = lines[bounds[3][0]:bounds[3][1]]
    assert "Where a cycle's time goes" in cycle and "12.23 min" in cycle
    # the chart says the speed the sewing runs at, and the set speed it comes from (Jan 1)
    assert "Sewing runs at an average of 600 stitches a minute, 75% of the set 800. Stops are the color changes, " \
        "trims, the frame change and any" in cycle
    assert "Stitch count per logo" in cycle and "Order quantity" in cycle
    materials = lines[bounds[4][0]:bounds[4][1]]
    assert "Cones of needle thread" in materials and "2,205" in materials
    cost = lines[bounds[5][0]:bounds[5][1]]
    assert "What the cones to buy pay for" in cost and "230.00" in cost
    math_part = "\n".join(lines[math:end]).replace("\n", "")
    # Each result ends on the figure the answer and tables show, at their decimals (Dec 23)
    assert "= ((((7340) × (1) × (6)) ÷ (1000)) × ((1) + ((20) ÷ (100)))) = 52.85 m" in math_part
    assert "Pieces per shift, per head = ((Pieces per hour, per head) × (Shift length (h)))" in math_part
    appendix = lines[end:]
    assert "Every result row" in appendix and "Settings used" in appendix and "Heads compared" in appendix
    # no label is cut short: long cells wrap onto a second line instead
    assert "…" not in "\n".join(lines)
    assert "Cost (PowerUser and Admin only)" in " ".join(appendix)


def test_the_pdf_speaks_spanish(saved):
    c, view = saved
    lines = pdf_text(c.get(f"/api/results/{view['id']}/export/pdf?lang=es&units=us").content).splitlines()
    assert "Lo que responde este reporte" in lines and "Ritmo" in lines and "Tiempo para terminar" in lines
    assert "Personas y cabezas" in lines and "Logo y orden" in lines
    assert "El cálculo detrás de cada número" in lines and "Anexo: tablas completas" in lines
    # no Spanish label or value is cut short in the conditions or the tiles
    assert "…" not in "\n".join(lines)


def test_the_xlsx_has_a_sheet_per_section_with_live_formulas_on_named_cells(saved):
    c, view = saved
    book = load_workbook(io.BytesIO(c.get(f"/api/results/{view['id']}/export/xlsx?lang=en&units=us").content))
    assert book.sheetnames[:9] == ["Summary", "Rate", "Time to finish", "People and heads", "Logo and order",
                                   "Materials", "Cost", "Math", "Inputs"]
    summary = book["Summary"]
    assert [summary.cell(r, 2).value for r in range(7, 13)] == ["=head_pieces_hour", "=hours_order", "=people_needed",
                                                                 "=cycle_min", "=cones_min", "=cost_order_up"]
    assert summary.cell(7, 5).hyperlink.location == "'Rate'!A1"
    names = book.defined_names
    for code in ("quantity", "stitches", "needle_m_piece", "cycle_min", "pieces_week", "cones_up", "shift_h",
                 "head_pieces_hour", "head_pieces_shift", "op_pieces_shift", "job_pieces_shift", "shifts_order",
                 "head_wait"):
        assert code in names, code
    formulas, sources = {}, {}
    for ws in book.worksheets:
        for row in ws.iter_rows(min_row=1):
            if len(row) > 5 and row[2].value and row[1].value:
                formulas[row[2].value] = row[3].value
                sources[row[2].value] = row[5].value
    # Full precision, shown at the page's decimals by the cell's format, so a recalculated sheet ends on the answer
    assert formulas["pieces_week"] == "=((pieces_hour)*(hours_week))"
    assert formulas["head_pieces_hour"] == "=((60)/(head_min))"
    assert formulas["head_pieces_shift"] == "=((head_pieces_hour)*(shift_h))"
    assert formulas["needle_m_piece"] == "=((((stitches)*(logos)*(needle_mm))/(1000))*((1)+((waste)/(100))))"
    assert formulas["cones_up"] == "=ROUNDUP(ROUND((cones_exact),9),0)"
    assert sources["quantity"] == "typed" and sources["logos"] == "default (left empty)"
    assert sources["shift_h"] == "default"
    assert all(book[t]._charts for t in ("Rate", "People and heads", "Logo and order", "Cost"))


def test_the_settings_table_shows_the_hours_a_run_used_when_the_setting_is_left_empty(saved):
    c, view = saved
    rows = list(csv.reader(io.StringIO(c.get(f"/api/results/{view['id']}/export/csv").content.decode("utf-8-sig"))))
    row = next(r for r in rows if r and r[0] == "Machine hours per week")
    assert row[1] == "46" and "2027" in row[3]


@pytest.mark.parametrize("inputs", [SAMPLE, {**JOB, "machine_id": "machine-1", "due_date": None}],
                         ids=["sample", "single head with a due date"])
def test_every_formula_stores_its_value_for_a_previewer_that_does_not_calculate(app, tmp_path, inputs):
    """A file browser's or a mail program's quick look shows stored values only: each formula carries one."""
    import datetime
    if "due_date" in inputs:
        inputs = {**inputs, "due_date": (datetime.date.today() + datetime.timedelta(days=14)).isoformat()}
    c = local(app)
    view = c.post("/api/calculate", json={"inputs": inputs}).json()
    for lang in ("en", "es"):
        path = tmp_path / f"{lang}.xlsx"
        path.write_bytes(c.get(f"/api/results/{view['id']}/export/xlsx?lang={lang}&units=us").content)
        formulas, values = load_workbook(path), load_workbook(path, data_only=True)
        empty = [(ws.title, cell.coordinate) for ws in formulas.worksheets for row in ws.iter_rows() for cell in row
                 if cell.data_type == "f" and values[ws.title][cell.coordinate].value is None]
        count = sum(cell.data_type == "f" for ws in formulas.worksheets for row in ws.iter_rows() for cell in row)
        assert count > 100 and empty == [], empty[:5]
        assert values.worksheets[0]["B7"].value == pytest.approx(view["output"]["rate"]["per_head_hour"], abs=0.05)


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice is not installed here")
def test_the_stored_values_are_the_ones_a_spreadsheet_program_calculates(app, tmp_path):
    """Strip the stored values, let LibreOffice calculate every formula, and compare: the stored ones are the same."""
    import datetime
    c = local(app)
    due = (datetime.date.today() + datetime.timedelta(days=14)).isoformat()
    view = c.post("/api/calculate", json={"inputs": {**SAMPLE, "due_date": due}}).json()
    source = tmp_path / "stored.xlsx"
    source.write_bytes(c.get(f"/api/results/{view['id']}/export/xlsx?lang=es&units=us").content)
    stored = load_workbook(source, data_only=True)
    bare = tmp_path / "bare.xlsx"
    load_workbook(source).save(bare)  # openpyxl saves the formulas without their values
    out = tmp_path / "out"
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out), str(bare)],
                   check=True, capture_output=True, timeout=180)
    calculated = load_workbook(out / "bare.xlsx", data_only=True)
    formulas = load_workbook(source)
    checked = 0
    for ws in formulas.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if cell.data_type != "f":
                    continue
                mine, theirs = stored[ws.title][cell.coordinate].value, calculated[ws.title][cell.coordinate].value
                if isinstance(mine, str):
                    assert mine == theirs, (ws.title, cell.coordinate)
                else:
                    assert mine == pytest.approx(theirs, abs=1e-6), (ws.title, cell.coordinate)
                checked += 1
    assert checked > 100


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice is not installed here")
@pytest.mark.parametrize("inputs", [SAMPLE, {**JOB, "topping": True}], ids=["sample", "worked example"])
def test_a_spreadsheet_program_lands_on_the_same_numbers_as_the_page(app, tmp_path, inputs):
    c = local(app)
    view = c.post("/api/calculate", json={"inputs": inputs, "one_run": {"cone_change_on": True}}).json()
    source = tmp_path / "result.xlsx"
    source.write_bytes(c.get(f"/api/results/{view['id']}/export/xlsx?lang=en&units=us").content)
    out = tmp_path / "out"
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out), str(source)],
                   check=True, capture_output=True, timeout=180)
    book = load_workbook(out / "result.xlsx", data_only=True)
    checked = 0
    for ws in book.worksheets:
        for row in ws.iter_rows(min_row=1, values_only=True):
            if len(row) > 6 and row[2] and isinstance(row[6], str) and row[6].startswith("= "):
                written = row[6].rsplit("= ", 1)[-1].split()[0]
                places = len(written.partition(".")[2])
                assert mathview.rounded(row[3], places) == float(written), (ws.title, row[1])
                checked += 1
    assert checked > 30
    assert book["Summary"]["B7"].value == pytest.approx(view["output"]["rate"]["per_head_hour"], abs=0.05)


def test_the_xlsx_tables_hold_numbers_as_numbers_with_the_pages_decimals(saved):
    c, view = saved
    book = load_workbook(io.BytesIO(c.get(f"/api/results/{view['id']}/export/xlsx?lang=en&units=us").content))
    import re
    looks_numeric = re.compile(r"^-?[\d,]+(\.\d+)?$")
    for title in ("Result", "Heads compared", "Settings used"):
        texts = [cell.value for row in book[title].iter_rows(min_row=2) for cell in row
                 if isinstance(cell.value, str) and looks_numeric.match(cell.value)]
        assert texts == [], title
    rows = {r[1].value: r for r in book["Result"].iter_rows(min_row=2)}
    length = rows["Needle thread: Thread item 1 (Color 1, tex 27), length"][3]
    assert isinstance(length.value, float) and length.number_format == "#,##0.0"


def test_the_xlsx_words_and_chart_data_are_formulas_on_the_named_cells(saved):
    c, view = saved
    book = load_workbook(io.BytesIO(c.get(f"/api/results/{view['id']}/export/xlsx?lang=en&units=us").content))
    summary, people, cycle, rate = book["Summary"], book["People and heads"], book["Logo and order"], book["Rate"]
    # Each answer's detail line on the summary, each condition and each answer sentence follow the inputs.
    assert all(str(summary.cell(r, 4).value).startswith("=") for r in range(7, 13))
    assert all(str(rate.cell(r, 3).value).startswith("=") for r in range(7, 11))
    sentences = [cycle.cell(r, 2).value for r in range(1, cycle.max_row + 1)]
    # Sewing and stops add up to the cycle as shown, in the workbook too (largest remainder, Dec 23); sewing keeps the
    # math view's own rounding and stops take the gap (sweep, Dec 23)
    split = next(s for s in sentences if str(s).startswith('="Sewing "&FIXED(ROUND(sew_min,2),2)'))
    assert '&" min · stops "&FIXED(ROUND(cycle_min-sew_min,2)+ROUND(ROUND(cycle_min,2)-' in split
    rate_lines = [rate.cell(r, 2).value for r in range(1, rate.max_row + 1)]
    assert ('="Per head: "&FIXED(head_pieces_hour,1)&" an hour · "&FIXED(head_pieces_shift,1)&" a shift of "'
            '&(shift_h)&" h"') in rate_lines
    chart = [people.cell(r, 4).value for r in range(1, people.max_row + 1)
             if str(people.cell(r, 4).value).startswith("=60/(")]
    assert len(chart) == len(view["output"]["head_comparison"])
    assert [rate.cell(r, 4).value for r in range(1, rate.max_row + 1)
            if str(rate.cell(r, 4).value).endswith("_shift")] == ["=head_pieces_shift", "=op_pieces_shift",
                                                                   "=job_pieces_shift"]


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice is not installed here")
def test_a_changed_input_rewrites_the_xlsx_words_and_chart_as_a_fresh_run_would(app, tmp_path):
    """Change the stitches on the Inputs sheet, recalculate, and every sentence, condition and chart bar matches the
    workbook of a run made with those stitches from the start."""
    c = local(app)

    def export(inputs, name):
        view = c.post("/api/calculate", json={"name": "Sample order", "inputs": inputs}).json()
        path = tmp_path / f"{name}.xlsx"
        path.write_bytes(c.get(f"/api/results/{view['id']}/export/xlsx?lang=en&units=us").content)
        return path

    edited = export(SAMPLE, "edited")
    book = load_workbook(edited)
    inputs = book["Inputs"]
    row = next(r for r in range(1, inputs.max_row + 1) if inputs.cell(r, 3).value == "stitches")
    inputs.cell(row, 4).value = 9000
    book.save(edited)
    fresh = export({**SAMPLE, "stitches": "9000"}, "fresh")
    out = tmp_path / "out"
    for path in (edited, fresh):
        subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out), str(path)],
                       check=True, capture_output=True, timeout=180)
    a = load_workbook(out / "edited.xlsx", data_only=True)
    b = load_workbook(out / "fresh.xlsx", data_only=True)
    compared = 0
    for title in ("Summary", "Rate", "Time to finish", "People and heads", "Logo and order", "Materials", "Cost",
                  "Math"):
        for r in range(4, b[title].max_row + 1):
            for col in range(2, 6):  # B to E: values, conditions, sentences, chart data; F and G are the formula text
                want, got = b[title].cell(r, col).value, a[title].cell(r, col).value
                if isinstance(want, float):
                    assert got == pytest.approx(want, abs=1e-9), (title, r, col)
                else:
                    assert got == want, (title, r, col)
                compared += want is not None
    assert compared > 100
    assert a["Logo and order"]["C7"].value == "9,000"


def _named(book, code):
    sheet, ref = next(iter(book.defined_names[code].destinations))
    return book[sheet][ref.replace("$", "")].value


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice is not installed here")
def test_changing_heads_in_the_xlsx_follows_the_hooping_rule_as_the_app_does(app, tmp_path):
    """A single head hooped on the machine, changed to 6 heads on the Inputs sheet, recalculates as a 6-head machine on
    spare frames: the hoop change comes back into the cycle and the handling leaves the machine side."""
    c = local(app)
    single = {"stitches": "2000", "colors": "3", "quantity": "1000", "machine_id": "machine-1", "heads_per_operator": "1"}

    def export(inputs, name):
        view = c.post("/api/calculate", json={"name": "Heads", "inputs": inputs}).json()
        path = tmp_path / f"{name}.xlsx"
        path.write_bytes(c.get(f"/api/results/{view['id']}/export/xlsx?lang=en&units=us").content)
        return view, path

    _, edited = export(single, "edited")
    book = load_workbook(edited)
    inputs = book["Inputs"]
    row = next(r for r in range(1, inputs.max_row + 1) if inputs.cell(r, 3).value == "heads")
    inputs.cell(row, 4).value = 6
    book.save(edited)
    fresh_view, fresh = export({**single, "machine_id": "machine-2"}, "fresh")
    out = tmp_path / "out"
    for path in (edited, fresh):
        subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out), str(path)],
                       check=True, capture_output=True, timeout=180)
    a = load_workbook(out / "edited.xlsx", data_only=True)
    b = load_workbook(out / "fresh.xlsx", data_only=True)
    for code in ("on_machine", "events_s", "cycle_min", "head_min_machine", "head_min", "min_piece", "pieces_week",
                 "operators", "people_needed", "op_pieces_week"):
        assert _named(a, code) == pytest.approx(_named(b, code), abs=1e-9), code
    # 6 heads, 1 per operator: the machine's 2.933 min a head limits; 60 / (2.9333 / 6) x 46 h = 5,645.5 a week
    assert _named(a, "on_machine") == 0
    assert _named(a, "pieces_week") == pytest.approx(fresh_view["output"]["capacity"]["pieces_per_week"], abs=1e-6)


def test_a_person_and_an_operator_read_in_the_singular(saved, app):
    c = local(app)
    view = c.post("/api/calculate", json={"inputs": {"stitches": "2000", "colors": "3", "quantity": "1000",
                                                     "machine_id": "machine-1", "heads_per_operator": "1"}}).json()
    steps = {s["key"]: s for s in view["math"]}
    assert steps["operators"]["result"] == "1 person"
    lines = pdf_text(c.get(f"/api/results/{view['id']}/export/pdf?lang=es&units=us").content).splitlines()
    text = " ".join(lines)
    assert "1 personas" not in text and "1 people" not in text and "1 heads" not in text
    assert "1 operadores" not in text
    assert "1.00 operadores para 1 cabeza, 1 cabezas cada uno" not in text
    assert "Personas necesarias" in text and "persona" in text


def test_the_spanish_pdf_reads_in_spanish(app):
    c = local(app)
    view = c.post("/api/calculate", json={"inputs": {"stitches": "2000", "colors": "3", "quantity": "1000",
                                                     "machine_id": "machine-1"}}).json()
    text = " ".join(pdf_text(c.get(f"/api/results/{view['id']}/export/pdf?lang=es&units=us").content).splitlines())
    assert "al ritmo del operador" in text and "de el" not in text
    assert "Embastado en la máquina: la cabeza se detiene mientras se maneja cada pieza" in text
    assert "estimado; tómelo en su propio piso" in text and "time it on your floor" not in text
    # the operator conditions read whole, and the labels shortened for them too
    assert "Embastado en la máquina" in text and "Manejo por pieza 2.5 min" in text
    assert "Horas por semana 46 h" in text and "Comparar hasta 1" in text


NAMED = {**SAMPLE, "product": "  Example polo, style 1001 ", "description": "Example knit, left chest"}


def test_page_one_and_every_export_name_the_product_the_numbers_are_for(app):
    c = local(app)
    view = c.post("/api/calculate", json={"name": "Sample order", "inputs": NAMED}).json()
    # Trimmed, kept with the result's inputs, never part of the calculation
    assert view["inputs"]["product"] == "Example polo, style 1001"
    assert view["inputs"]["description"] == "Example knit, left chest"
    plain = c.post("/api/preview", json={"name": "Sample order", "inputs": SAMPLE}).json()
    assert {k: v for k, v in view["output"].items() if k != "inputs_used"} == \
        {k: v for k, v in plain["output"].items() if k != "inputs_used"}
    url = f"/api/results/{view['id']}/export"
    subject = "Product: Example polo, style 1001 · Example knit, left chest"
    lines = pdf_text(c.get(f"{url}/pdf?lang=en&units=us").content).splitlines()
    # The product line sits under the result's name, ahead of the first answer
    assert subject in lines
    assert lines.index("Sample order") < lines.index(subject) < lines.index("Rate")
    # Each section's running footer names the product too, so a loose page still says what it is about
    assert "Section 1 of 6 · Rate · Sample order · Example polo, style 1001" in lines
    spanish = pdf_text(c.get(f"{url}/pdf?lang=es&units=us").content).splitlines()
    assert "Producto: Example polo, style 1001 · Example knit, left chest" in spanish
    rows = list(csv.reader(io.StringIO(c.get(f"{url}/csv?lang=en&units=us").content.decode("utf-8-sig"))))
    assert ["Product", "Example polo, style 1001"] in rows and ["Description", "Example knit, left chest"] in rows
    book = load_workbook(io.BytesIO(c.get(f"{url}/xlsx?lang=en&units=us").content))
    assert book.worksheets[0].cell(4, 1).value == subject
    heads = [ws.cell(1, 1).value for ws in book.worksheets if str(ws.cell(1, 1).value).startswith("Section ")]
    assert len(heads) == 6 and all(head.endswith("Sample order · Example polo, style 1001") for head in heads)
    # The hand-off file is versioned with the other calculators: it is left as it was
    assert "product" not in c.get(f"{url}/json").text


def test_an_order_that_names_no_product_says_so_on_page_one(saved):
    c, view = saved
    url = f"/api/results/{view['id']}/export"
    lines = pdf_text(c.get(f"{url}/pdf?lang=en&units=us").content).splitlines()
    assert "Product: not named in the order" in lines
    spanish = pdf_text(c.get(f"{url}/pdf?lang=es&units=us").content).splitlines()
    assert "Producto: no se nombró en la orden" in spanish
    book = load_workbook(io.BytesIO(c.get(f"{url}/xlsx?lang=en&units=us").content))
    assert book.worksheets[0].cell(4, 1).value == "Product: not named in the order"
    heads = [ws.cell(1, 1).value for ws in book.worksheets if str(ws.cell(1, 1).value).startswith("Section ")]
    assert heads and all(head.endswith("· Sample order") for head in heads)
    rows = list(csv.reader(io.StringIO(c.get(f"{url}/csv?lang=en&units=us").content.decode("utf-8-sig"))))
    assert ["Product", "not named in the order"] in rows and ["Description", ""] in rows


def test_a_description_alone_is_named_without_saying_the_product_is_missing(app):
    c = local(app)
    view = c.post("/api/calculate", json={"inputs": {**SAMPLE, "description": "Example knit"}}).json()
    url = f"/api/results/{view['id']}/export"
    lines = pdf_text(c.get(f"{url}/pdf?lang=en&units=us").content).splitlines()
    assert "Product: Example knit" in lines and "Product: not named in the order" not in lines
    rows = list(csv.reader(io.StringIO(c.get(f"{url}/csv?lang=en&units=us").content.decode("utf-8-sig"))))
    assert ["Product", ""] in rows and ["Description", "Example knit"] in rows


def test_a_product_starting_like_a_formula_stays_text_in_the_spreadsheets(app):
    c = local(app)
    view = c.post("/api/calculate", json={"name": "Sample order", "inputs": {**SAMPLE, "product": "=1+1"}}).json()
    url = f"/api/results/{view['id']}/export"
    book = load_workbook(io.BytesIO(c.get(f"{url}/xlsx?lang=en&units=us").content))
    heads = [ws.cell(1, 1).value for ws in book.worksheets if str(ws.cell(1, 1).value).startswith("Section ")]
    assert heads and all(head.endswith("Sample order · =1+1") for head in heads)
    assert ["Product", "'=1+1"] in list(csv.reader(io.StringIO(
        c.get(f"{url}/csv?lang=en&units=us").content.decode("utf-8-sig"))))


@pytest.mark.parametrize(("lang", "line"), [("en", "Made by Manuel Campos for the manufacturing industry · Page {n}"),
                                           ("es", "Hecho por Manuel Campos para la industria manufacturera · Página {n}")])
def test_every_page_footer_carries_the_short_author_line_and_its_page_in_its_half(saved, lang, line):
    # The owner's footer (Dec 23): one short author line, no font or icon list, on every page of the report
    c, view = saved
    data = c.get(f"/api/results/{view['id']}/export/pdf?lang={lang}&units=us").content
    lines = pdf_text(data).splitlines()
    pages = len(re.findall(rb"/Type\s*/Page\b", data))
    assert pages > 1 and [line.format(n=n) in lines for n in range(1, pages + 1)] == [True] * pages
    text = "\n".join(lines)
    for gone in ("By Manuel", "Por Manuel", "Open Font", "Tabler", "Phosphor", "Embroidery calculator · Made",
                 "Calculadora de bordado · Hecho"):
        assert gone not in text
    # The line fits the footer's right half with a three-digit page, so it never runs into the section's name
    from app.report_kit import _Pdf
    pdf = _Pdf(line)
    pdf.set_font("Sans", "", 8)
    assert pdf.get_string_width(line.format(n=999)) <= pdf.epw / 2


def test_a_long_section_label_is_cut_to_its_half_of_the_footer():
    from app.report_kit import _Pdf
    pdf = _Pdf("Embroidery calculator · Page {n}")
    pdf.set_font("Sans", "", 8)
    width = pdf.epw / 2 - 2
    label = "Sección 3 de 6 · Personas y cabezas · Orden de muestra · " + "x" * 120
    cut = pdf.fit(label, width)
    assert cut.endswith("…") and pdf.get_string_width(cut) <= width
    assert pdf.fit("Section 1 of 6", width) == "Section 1 of 6"


@pytest.mark.parametrize(("field", "limit"), [("product", 120), ("description", 240)])
def test_a_product_past_its_limit_stops_the_run_and_names_it(app, field, limit):
    c = local(app)
    # Spaces around it are trimmed before the limit
    ok = c.post("/api/preview", json={"inputs": {**SAMPLE, field: "  " + "x" * limit + "  "}})
    assert ok.status_code == 200 and ok.json()["inputs"][field] == "x" * limit
    bad = c.post("/api/preview", json={"inputs": {**SAMPLE, field: "x" * (limit + 1)}})
    assert bad.status_code == 422
    assert bad.json()["detail"] == {"error": "too_long", "field": field, "params": {"maximum": limit}}
    wrong = c.post("/api/preview", json={"inputs": {**SAMPLE, field: 7}})
    assert wrong.status_code == 422 and wrong.json()["detail"]["error"] == "bad_request"



def _pages(pdf: bytes) -> int:
    return max(int(n) for n in re.findall(r"(?:Page|Página) (\d+)$", pdf_text(pdf), re.M))


def test_a_product_and_description_at_their_limits_keep_the_cover_on_page_one(app):
    c = local(app)
    longest = {**SAMPLE, "product": "W" * 120, "description": "W" * 240}
    plain = c.post("/api/calculate", json={"name": "Sample order", "inputs": SAMPLE}).json()
    named = c.post("/api/calculate", json={"name": "Sample order", "inputs": longest}).json()
    for lang, meta in (("en", "Run on"), ("es", "Calculado")):
        plain_pdf, named_pdf = (c.get(f"/api/results/{v['id']}/export/pdf?lang={lang}&units=us").content
                                for v in (plain, named))
        # The cover's product line stops at two lines, the second ending in an ellipsis, so no page is added
        assert _pages(named_pdf) == _pages(plain_pdf)
        lines = pdf_text(named_pdf).splitlines()
        start = lines.index("Sample order") + 1
        subject = lines[start:next(i for i in range(start, len(lines)) if lines[i].startswith(meta))]
        assert len(subject) == 2 and subject[0].startswith("Produc") and subject[-1].endswith("…")
    # The spreadsheets keep the whole text
    book = load_workbook(io.BytesIO(c.get(f"/api/results/{named['id']}/export/xlsx?lang=en&units=us").content))
    assert book.worksheets[0].cell(4, 1).value == f'Product: {"W" * 120} · {"W" * 240}'


@pytest.mark.parametrize("field", ["product", "description"])
def test_a_line_break_inside_the_product_stops_the_run_and_names_it(app, field):
    c = local(app)
    bad = c.post("/api/preview", json={"inputs": {**SAMPLE, field: "Example polo\nstyle 1001"}})
    assert bad.status_code == 422
    assert bad.json()["detail"] == {"error": "bad_request", "field": field, "params": {}}
    # A line break at either end is only space around the text, and is trimmed
    ok = c.post("/api/preview", json={"inputs": {**SAMPLE, field: "Example polo\n"}})
    assert ok.status_code == 200 and ok.json()["inputs"][field] == "Example polo"


@pytest.mark.parametrize("name", ["W" * 120, ("Example polo order for the spring season, left chest logo, lot 17, "
                                             "second run after the color change on the sleeve")[:120],
                                  ("WWWW " * 24).strip(), "Ab\n" * 39 + "Ab"],
                         ids=["widest letters", "words", "wide words", "line breaks"])
def test_a_long_result_name_wraps_on_the_cover_and_the_cover_keeps_one_page(app, name):
    c = local(app)
    # The fullest cover: six answers, every input that can take a default left empty, a due date, and the product at
    # both its limits
    fullest = {"stitches": "7340", "colors": "1", "quantity": "2100", "due_date": (date.today() + timedelta(days=60)).isoformat(),
               "product": "W" * 120, "description": "W" * 240}
    short = c.post("/api/calculate", json={"name": "Order", "inputs": fullest}).json()
    long = c.post("/api/calculate", json={"name": name, "inputs": fullest}).json()
    for lang, meta in (("en", "Run on"), ("es", "Calculado")):
        short_pdf, long_pdf = (c.get(f"/api/results/{v['id']}/export/pdf?lang={lang}&units=us").content
                               for v in (short, long))
        assert _pages(long_pdf) == _pages(short_pdf)
        lines = pdf_text(long_pdf).splitlines()
        top = lines.index("Embroidery calculator" if lang == "en" else "Calculadora de bordado") + 1
        title = lines[top:next(i for i in range(top, len(lines)) if lines[i].startswith("Produc"))]
        # Too long for one line, it wraps to two rather than running off the page; the second ends in an ellipsis
        # only when the name needs more
        assert len(title) == 2
        typed = " ".join(name.split())
        if name.startswith("W"):
            # Cut at the end of the second line, which goes on with the name as typed after the first
            assert title[-1].endswith("…")
            assert typed[len(title[0]):].lstrip().startswith(title[-1][:-1].rstrip())
        else:
            assert " ".join(title) == typed
        assert any(line.startswith(meta) for line in lines[top:top + 6])
        # The cover's closing note sits above page 1's footer, so nothing of the cover spilled
        footer = next(i for i, line in enumerate(lines) if line.endswith((" Page 1", " Página 1")))
        note = next(i for i, line in enumerate(lines) if line.endswith(("are at the end.", "van al final.")))
        assert note < footer


def test_an_unnamed_result_reads_as_an_order_in_the_reports_language(app):
    c = local(app)
    view = c.post("/api/calculate?lang=es", json={"inputs": SAMPLE}).json()
    n = view["id"]
    # Stored with no name (a code), so no stored English word stands for it
    assert c.get("/api/results").json()[0]["name"] == ""
    # The screen and every export read it in their own language, whichever language saved it
    assert view["name"] == f"Orden {n}"
    assert c.get(f"/api/results/{n}?lang=en").json()["name"] == f"Order {n}"
    url = f"/api/results/{n}/export"
    spanish = pdf_text(c.get(f"{url}/pdf?lang=es&units=us").content).splitlines()
    assert f"Orden {n}" in spanish and f"Order {n}" not in spanish
    assert any(line.endswith(f"· Orden {n}") for line in spanish if line.startswith("Sección 1 de 6"))
    english = pdf_text(c.get(f"{url}/pdf?lang=en&units=us").content).splitlines()
    assert f"Order {n}" in english
    rows = list(csv.reader(io.StringIO(c.get(f"{url}/csv?lang=es&units=us").content.decode("utf-8-sig"))))
    assert ["Resultado", f"Orden {n}"] in rows
    book = load_workbook(io.BytesIO(c.get(f"{url}/xlsx?lang=es&units=us").content))
    assert book.worksheets[0].cell(2, 1).value == f"Orden {n}"
    # A typed name stays as typed in either language
    typed = c.post("/api/calculate?lang=es", json={"name": "Order for the spring run", "inputs": SAMPLE}).json()
    assert typed["name"] == "Order for the spring run"
    # A typed name that looks like another result's default name stays as typed (E16)
    other = c.post("/api/calculate?lang=es", json={"name": "Order 1", "inputs": SAMPLE}).json()
    assert other["id"] != 1 and other["name"] == "Order 1"
    assert c.get(f"/api/results/{other['id']}?lang=es").json()["name"] == "Order 1"


# The sweep's stitch-count job (Dec 22): sewing 16,095 / 450 = 35.7667 min and stops 148 s = 2.4667 min make a
# 38.2333 min cycle. Rounded alone, 35.77 + 2.47 = 38.24 against 38.23, and the two parts tie for the missing
# hundredth; the split used to take it from sewing (35.76), which the math view shows on its own line as 35.77.
# Since Jan 1 a hoop of 3 sews 3 logos and the machine averages 75% of its set speed, so the tie is kept with one hoop
# per piece and the running speed at 100% for this run.
E3 = {"stitches": 16095, "colors": 10, "trims": 17, "quantity": 4274, "machine_id": "machine-3", "pieces_per_hoop": 1}
E3_RUN = {"inputs": E3, "one_run": {"running_speed_percent": 100}}


@pytest.mark.parametrize("lang,split", [("en", "Sewing 35.77 min · stops 2.46 min"),
                                        ("es", "Costura 35.77 min · paros 2.46 min")])
def test_sewing_reads_the_same_in_the_split_and_in_the_math_and_the_parts_add_up(app, lang, split):
    c = local(app)
    view = c.post("/api/calculate", json=E3_RUN).json()
    assert view["output"]["machine"]["sew_min"] == pytest.approx(16095 / 450)  # the figure itself is unchanged
    text = pdf_text(c.get(f"/api/results/{view['id']}/export/pdf?lang={lang}").content)
    flat = re.sub(r"\s+", " ", text)
    assert split in flat
    assert "= (( 16095 ) ÷ ( 450 )) = 35.77 min" in flat and ")) = 38.23 min" in flat
    assert "35.76 min" not in flat


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice is not installed here")
def test_the_xlsx_split_recalculates_to_the_typed_report(app, tmp_path):
    c = local(app)
    view = c.post("/api/calculate", json=E3_RUN).json()
    source = tmp_path / "e3.xlsx"
    source.write_bytes(c.get(f"/api/results/{view['id']}/export/xlsx").content)
    bare = tmp_path / "bare.xlsx"
    load_workbook(source).save(bare)  # the formulas without their stored values
    out = tmp_path / "out"
    subprocess.run(["soffice", "--headless", "--calc", "--convert-to", "xlsx", "--outdir", str(out), str(bare)],
                   check=True, capture_output=True, timeout=180)
    stored = load_workbook(source, data_only=True)["Logo and order"]
    calculated = load_workbook(out / "bare.xlsx", data_only=True)["Logo and order"]
    lines = [(cell.coordinate, cell.value) for row in stored.iter_rows() for cell in row
             if isinstance(cell.value, str) and cell.value.startswith("Sewing ")]
    assert [v for _, v in lines] == ["Sewing 35.77 min · stops 2.46 min"]
    assert calculated[lines[0][0]].value == lines[0][1]


@pytest.mark.parametrize("lang", ["en", "es"])
def test_a_year_takes_no_thousands_separator_on_the_page_or_in_any_export(app, lang):
    c = local(app)
    view = c.post("/api/calculate", json={"inputs": SAMPLE}).json()
    shown = c.get(f"/api/results/{view['id']}?lang={lang}").json()["shown"]
    year = "Plan year" if lang == "en" else "Año del plan"
    assert next(r for r in shown["settings"] if r[0] == year)[1] == "2027"
    rows = list(csv.reader(io.StringIO(
        c.get(f"/api/results/{view['id']}/export/csv?lang={lang}").content.decode("utf-8-sig"))))
    assert next(r for r in rows if r and r[0] == year)[1] == "2027"
    book = load_workbook(io.BytesIO(c.get(f"/api/results/{view['id']}/export/xlsx?lang={lang}").content))
    cells = [cell for ws in book for row in ws.iter_rows() for cell in row if cell.value == 2027]
    assert cells and all(cell.number_format == "0" for cell in cells)
    text = pdf_text(c.get(f"/api/results/{view['id']}/export/pdf?lang={lang}").content)
    assert "2,027" not in text and "2027" in text
    # A number that is not a year keeps its separator: the order's 2,100 pieces
    assert "2,100" in text


@pytest.mark.parametrize("lang,stem", [("en", "result"), ("es", "resultado")])
def test_downloads_are_named_in_the_exports_language_and_the_hand_off_keeps_its_name(saved, lang, stem):
    c, view = saved
    n = view["id"]
    for fmt in ("pdf", "xlsx", "csv"):
        disposition = c.get(f"/api/results/{n}/export/{fmt}?lang={lang}").headers["content-disposition"]
        assert disposition == f'attachment; filename="{stem}-{n}.{fmt}"'
    assert (c.get(f"/api/results/{n}/export/json").headers["content-disposition"]
            == f'attachment; filename="result-{n}-handoff.json"')
