"""The PDF and XLSX reports: they lead with the answer, name the defaults, carry the math, and the XLSX math is live."""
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


def test_the_pdf_leads_with_the_answer_then_what_to_buy_the_defaults_and_the_math(saved):
    c, view = saved
    lines = pdf_text(c.get(f"/api/results/{view['id']}/export/pdf?lang=en&units=us").content).splitlines()
    first = lines.index("Pieces per week")
    assert lines[first + 1] == "6,182.4"
    assert lines.index("Materials to buy") > first
    assert lines.index("Filled with defaults") > lines.index("Materials to buy")
    assert lines.index("The math behind every number") > lines.index("Filled with defaults")
    assert "2,100 pieces take 0.34 weeks · 15.63 machine hours" in lines
    assert "= ((((7340) × (1) × (6)) ÷ (1000)) × ((1) + ((20) ÷ (100)))) = 52.848 m" in lines
    text = "\n".join(lines)
    assert "Hoop: Hoop 1" in text and "Trims: 0" in text


def test_the_pdf_speaks_spanish(saved):
    c, view = saved
    lines = pdf_text(c.get(f"/api/results/{view['id']}/export/pdf?lang=es&units=us").content).splitlines()
    assert "Piezas por semana" in lines and "El cálculo detrás de cada número" in lines


def test_the_xlsx_math_is_live_formulas_on_named_cells(saved):
    c, view = saved
    book = load_workbook(io.BytesIO(c.get(f"/api/results/{view['id']}/export/xlsx?lang=en&units=us").content))
    assert book.sheetnames[:2] == ["Summary", "Math"]
    assert book["Summary"]["A5"].value == "=pieces_week"
    names = book.defined_names
    for code in ("quantity", "stitches", "needle_m_piece", "cycle_min", "pieces_week", "cones_up"):
        assert code in names, code
    math = book["Math"]
    formulas = {row[2].value: row[3].value for row in math.iter_rows(min_row=1) if row[2].value and row[1].value}
    assert formulas["pieces_week"] == "=ROUND(((pieces_hour)*(hours_week)),1)"
    assert formulas["needle_m_piece"] == "=ROUND(((((stitches)*(logos)*(needle_mm))/(1000))*((1)+((waste)/(100)))),6)"
    assert formulas["cones_up"] == "=ROUND(ROUNDUP(ROUND((cones_exact),9),0),0)"
    sources = {row[2].value: row[5].value for row in math.iter_rows(min_row=1) if row[2].value}
    assert sources["quantity"] == "typed" and sources["logos"] == "default (left empty)"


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
    for row in book["Math"].iter_rows(min_row=1, values_only=True):
        if row[2] and isinstance(row[6], str) and row[6].startswith("= "):
            shown = float(row[6].rsplit("= ", 1)[-1].split()[0])
            assert row[3] == pytest.approx(shown, abs=1e-9), row[1]
            checked += 1
    assert checked > 30
    assert book["Summary"]["A5"].value == pytest.approx(view["output"]["capacity"]["pieces_per_week"], abs=0.05)
