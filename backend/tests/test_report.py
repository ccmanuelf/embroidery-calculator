"""The PDF and XLSX reports: they lead with the answer, name the defaults, carry the math, and the XLSX math is live."""
import csv
import io
import shutil
import subprocess

import pytest
from openpyxl import load_workbook
from pdftext import pdf_text
from test_api import JOB, local

SAMPLE = {"stitches": "7340", "colors": "1", "quantity": "2100", "machine_id": "machine-4"}


@pytest.fixture
def saved(app):
    c = local(app)
    view = c.post("/api/calculate", json={"name": "Sample order", "inputs": SAMPLE}).json()
    return c, view


def test_the_pdf_opens_on_a_cover_of_four_answers_each_linking_to_its_section(saved):
    c, view = saved
    lines = pdf_text(c.get(f"/api/results/{view['id']}/export/pdf?lang=en&units=us").content).splitlines()
    cover = lines[:lines.index("Filled with defaults")]
    for label, value, link in (("Capacity", "6,182.4", "Section 1, page 2"), ("Cycle time", "9.38", "Section 2, page 3"),
                               ("Materials", "23", "Section 3, page 4"), ("Cost", "230.00", "Section 4, page 6")):
        assert cover[cover.index(label) + 1] == value
        assert link in cover
    assert "2,100 pieces take 0.34 weeks · 15.63 machine hours" in cover
    text = "\n".join(lines)
    assert "Hoop: \nHoop 1" in text and "Trims: \n0" in text


def test_every_section_stands_alone_with_its_question_conditions_answer_chart_and_math(saved):
    c, view = saved
    lines = pdf_text(c.get(f"/api/results/{view['id']}/export/pdf?lang=en&units=us").content).splitlines()
    titles = ("Capacity", "Cycle time", "Materials", "Cost")
    # each section's pages carry its name in the footer, so a printed section still says where it came from
    ends = [max(i for i, line in enumerate(lines) if line == f"Section {n} of 4 · {t} · Sample order")
            for n, t in enumerate(titles, start=1)]
    starts = [lines.index("Embroidery calculator · By Manuel Campos · Page 1") + 1] + [e + 2 for e in ends[:-1]]
    end = lines.index("Appendix: full tables")
    assert ends == sorted(ends) and ends[-1] < end
    bounds = list(zip(starts, ends, strict=True))
    for (a, b), title in zip(bounds, titles, strict=True):
        part = lines[a:b]
        assert part[0] == title
        assert "Conditions" in part and "The math behind it" in part, title
    # the sample's capacity, cycle time and cost each fit on one page, with their math
    assert [lines.count(f"Section {n} of 4 · {t} · Sample order") for n, t in enumerate(titles, start=1)] == [1, 1, 2, 1]
    capacity = lines[bounds[0][0]:bounds[0][1]]
    assert "Pieces a week by number of heads" in capacity and "6,182" in capacity
    assert "Machine hours per week" in capacity and "legal max 2027" in capacity
    cycle = lines[bounds[1][0]:bounds[1][1]]
    assert "Where a cycle's time goes" in cycle and "9.18 min" in cycle
    materials = "\n".join(lines[bounds[2][0]:bounds[2][1]])
    assert "= ((((7340) × (1) × (6)) ÷ (1000)) × ((1) + ((20) ÷ (100)))) = 52.848 m" in materials.replace("\n", "")
    assert "Cones of needle thread" in materials and "2,205" in materials
    cost = lines[bounds[3][0]:bounds[3][1]]
    assert "What the cones to buy pay for" in cost and "230.00" in cost
    appendix = lines[end:]
    assert "Every result row" in appendix and "Settings used" in appendix and "Heads compared" in appendix
    # no label is cut short: long cells wrap onto a second line instead
    assert "…" not in "\n".join(lines)
    assert "Cost (PowerUser and Admin only)" in " ".join(appendix)


def test_the_pdf_speaks_spanish(saved):
    c, view = saved
    lines = pdf_text(c.get(f"/api/results/{view['id']}/export/pdf?lang=es&units=us").content).splitlines()
    assert "Lo que responde este reporte" in lines and "Capacidad" in lines and "Tiempo de ciclo" in lines
    assert "El cálculo detrás" in lines and "Anexo: tablas completas" in lines


def test_the_xlsx_has_a_sheet_per_section_with_live_formulas_on_named_cells(saved):
    c, view = saved
    book = load_workbook(io.BytesIO(c.get(f"/api/results/{view['id']}/export/xlsx?lang=en&units=us").content))
    assert book.sheetnames[:6] == ["Summary", "Capacity", "Cycle time", "Materials", "Cost", "Inputs"]
    summary = book["Summary"]
    assert [summary.cell(r, 2).value for r in range(7, 11)] == ["=pieces_week", "=cycle_min", "=cones_up",
                                                                 "=cost_order_up"]
    assert summary.cell(7, 5).hyperlink.location == "'Capacity'!A1"
    names = book.defined_names
    for code in ("quantity", "stitches", "needle_m_piece", "cycle_min", "pieces_week", "cones_up"):
        assert code in names, code
    formulas, sources = {}, {}
    for ws in book.worksheets:
        for row in ws.iter_rows(min_row=1):
            if len(row) > 5 and row[2].value and row[1].value:
                formulas[row[2].value] = row[3].value
                sources[row[2].value] = row[5].value
    assert formulas["pieces_week"] == "=ROUND(((pieces_hour)*(hours_week)),1)"
    assert formulas["needle_m_piece"] == "=ROUND(((((stitches)*(logos)*(needle_mm))/(1000))*((1)+((waste)/(100)))),6)"
    assert formulas["cones_up"] == "=ROUND(ROUNDUP(ROUND((cones_exact),9),0),0)"
    assert sources["quantity"] == "typed" and sources["logos"] == "default (left empty)"
    assert book["Capacity"]._charts and book["Cycle time"]._charts and book["Cost"]._charts


def test_the_settings_table_shows_the_hours_a_run_used_when_the_setting_is_left_empty(saved):
    c, view = saved
    rows = list(csv.reader(io.StringIO(c.get(f"/api/results/{view['id']}/export/csv").content.decode("utf-8-sig"))))
    row = next(r for r in rows if r and r[0] == "Machine hours per week")
    assert row[1] == "46" and "2027" in row[3]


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
                shown = float(row[6].rsplit("= ", 1)[-1].split()[0])
                assert row[3] == pytest.approx(shown, abs=1e-9), (ws.title, row[1])
                checked += 1
    assert checked > 30
    assert book["Summary"]["B7"].value == pytest.approx(view["output"]["capacity"]["pieces_per_week"], abs=0.05)
