"""Reading a logo's DST file: what it gives, what it refuses, and how its numbers reach the result and every export.

Every DST file here is made in the test with pyembroidery's own writer, from made-up stitches: no real design or
customer file is in this repository.
"""

import csv
import io
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pdftext import pdf_text
from pyembroidery import EmbPattern, write_dst
from sqlalchemy import create_engine, inspect, text

from app import designfile, main
from app.designfile import DesignFileError, clean_name, read_dst

GRID_STEP = 50  # tenths of a millimetre between stitches, under the writer's longest stitch


def logo(blocks: list[int], trims: bool = True, width: int = 600, height: int = 400,
         step: int = GRID_STEP) -> tuple[bytes, dict]:
    """A made-up DST logo: one block of stitches per color, walking a grid row by row with no long move (a long move
    becomes jumps, which the reader would count as a trim), a trim after each block and a color stop between blocks.
    Returns the file's bytes and what a reader should find in it, worked out from the stitches placed."""
    points = []
    for row, y in enumerate(range(0, height + 1, step)):
        xs = list(range(0, width + 1, step))
        points += [(x, y) for x in (xs if row % 2 == 0 else xs[::-1])]
    assert sum(blocks) <= len(points), "the grid is too small for that many stitches"
    pattern, used, k = EmbPattern(), [], 0
    for i, count in enumerate(blocks):
        for _ in range(count):
            pattern.stitch_abs(*points[k])
            used.append(points[k])
            k += 1
        if trims:
            pattern.trim()
        if i < len(blocks) - 1:
            pattern.color_change()
    pattern.end()
    out = io.BytesIO()
    write_dst(pattern, out)
    xs, ys = [p[0] for p in used], [p[1] for p in used]
    expected = {"stitches": sum(blocks), "colors": len([b for b in blocks if b]),
                "trims": len(blocks) if trims else 0,
                "width_mm": (max(xs) - min(xs)) / 10, "height_mm": (max(ys) - min(ys)) / 10,
                "stitches_per_color": [b for b in blocks if b]}
    return out.getvalue(), expected


def hand_built() -> bytes:
    """A DST file built byte by byte from the record layout (header, 3-byte records), with no library: 30 stitches
    0.1 mm to the right, three jumps 0.1 mm to the right, a color stop, 20 stitches 0.1 mm down, the end. The same
    bytes as the browser test's file (frontend/tests/e2e/calculator.spec.ts)."""
    header = b"LA:e2e logo".ljust(designfile.HEADER_BYTES, b" ")
    records = [bytes([0x01, 0x00, 0x03])] * 30 + [bytes([0x01, 0x00, 0x83])] * 3 + [bytes([0x00, 0x00, 0xC3])] \
        + [bytes([0x80, 0x00, 0x03])] * 20 + [bytes([0x00, 0x00, 0xF3])]
    return header + b"".join(records)


# ------------------------------------------------------------------ the reader

def test_the_known_answer_built_by_hand_from_the_record_layout() -> None:
    # SPEC, Known-answer checks: 30 + 20 = 50 stitches; one stop between two blocks = 2 colors; three jumps after a
    # stitch = 1 trim; the stitches span x 0.1 to 3.3 mm (3.2 mm) and y 0 to 2.0 mm (2.0 mm).
    assert read_dst(hand_built(), "e2e-logo.dst") == {
        "name": "e2e-logo.dst", "format": "DST", "stitches": 50, "colors": 2, "trims": 1,
        "width_mm": 3.2, "height_mm": 2.0, "stitches_per_color": [30, 20]}


def test_a_design_past_the_limits_the_run_checks_is_refused_when_it_is_read() -> None:
    header = b"LA:x".ljust(designfile.HEADER_BYTES, b" ")
    stitch, stop, end = bytes([0x01, 0, 0x03]), bytes([0, 0, 0xC3]), bytes([0, 0, 0xF3])
    with pytest.raises(DesignFileError) as err:
        read_dst(header + (stitch + stop) * (designfile.MAX_COLORS + 1) + end, "many.dst")
    assert err.value.code == "too_many_colors"
    far = bytes([0x04, 0x04, 0x07])  # a stitch 9 + 27 + 81 = 117 tenths of a millimetre to the right
    with pytest.raises(DesignFileError) as err:
        read_dst(header + far * (designfile.MAX_MM * 10 // 117 + 2) + end, "wide.dst")
    assert err.value.code == "design_too_big"


def test_a_dst_file_gives_stitches_colors_trims_and_size() -> None:
    data, expected = logo([40, 30, 47])
    read = read_dst(data, "Logo 7.dst")
    assert read == {"name": "Logo 7.dst", "format": "DST", **expected}
    assert read["stitches"] == 117 and read["colors"] == 3 and read["trims"] == 3
    assert (read["width_mm"], read["height_mm"]) == (60.0, 40.0)


def test_colors_count_the_blocks_between_stops_and_a_stop_with_no_stitches_adds_none() -> None:
    # two stops in a row and one at the very end change no color the logo sews
    data, expected = logo([20, 0, 25, 0])
    read = read_dst(data, "a.dst")
    assert read["colors"] == 2 == expected["colors"] and read["stitches_per_color"] == [20, 25]
    one, _ = logo([30], trims=False)
    assert read_dst(one, "one.dst")["colors"] == 1 and read_dst(one, "one.dst")["trims"] == 0


def test_the_size_is_what_the_stitches_cover() -> None:
    data, _ = logo([13])  # one row of 13 stitches, 0 to 600 across, all on the first row
    read = read_dst(data, "row.dst")
    assert (read["width_mm"], read["height_mm"]) == (60.0, 0.0)


def test_the_size_line_rounds_as_the_page_rounds() -> None:
    # frontend/tests/unit/design-file.test.ts checks designSize() on the same values: 3.175 mm is exactly 0.125 in.
    from app.exports import design_file_line
    view = {"output": {"inputs_used": {"design_file": {"name": "a.dst", "width_mm": 3.175, "height_mm": 2.0}}}}
    assert design_file_line(view, "us") == "a.dst · 0.13 x 0.08 in"
    big = {"output": {"inputs_used": {"design_file": {"name": "b.dst", "width_mm": 200.0, "height_mm": 198.0}}}}
    assert design_file_line(big, "us") == "b.dst · 7.87 x 7.80 in"
    assert design_file_line(big, "metric") == "b.dst · 200.0 x 198.0 mm"


@pytest.mark.parametrize("data,name,code", [
    (b"", "a.dst", "empty_file"),
    (b"\x89PNG\r\n\x1a\n" + b"\x00" * 600, "picture.dst", "not_dst"),
    (b"just some words\n" * 50, "notes.dst", "not_dst"),
    (b"LA:short", "short.dst", "not_dst"),
])
def test_a_file_that_is_not_a_dst_design_is_refused_by_name(data: bytes, name: str, code: str) -> None:
    with pytest.raises(DesignFileError) as err:
        read_dst(data, name)
    assert err.value.code == code


def test_another_kind_of_file_is_refused_even_with_a_dst_inside() -> None:
    data, _ = logo([10])
    with pytest.raises(DesignFileError) as err:
        read_dst(data, "logo.pes")
    assert err.value.code == "not_dst"


def test_a_file_cut_short_has_no_end_and_is_refused() -> None:
    data, _ = logo([40, 30])
    with pytest.raises(DesignFileError) as err:
        read_dst(data[:-3], "cut.dst")
    assert err.value.code == "no_end"


def test_a_file_with_no_stitches_is_refused() -> None:
    data = b"LA:empty".ljust(designfile.HEADER_BYTES, b" ") + bytes([0, 0, 0xF3])
    with pytest.raises(DesignFileError) as err:
        read_dst(data, "empty.dst")
    assert err.value.code == "no_stitches"


def test_a_file_over_the_limit_is_refused_and_the_limit_is_the_request_limit() -> None:
    assert designfile.MAX_BYTES == main.MAX_BODY_BYTES
    data, _ = logo([10])
    with pytest.raises(DesignFileError) as err:
        read_dst(data + b"\x00" * designfile.MAX_BYTES, "big.dst")
    assert err.value.code == "file_too_large" and err.value.params == {"maximum_kb": 1000}


@pytest.mark.parametrize("given,shown", [
    ("../../etc/passwd.dst", "passwd.dst"),
    ("C:\\Users\\someone\\Logo.DST", "Logo.DST"),
    ("bad\x00\x1bname.dst", "badname.dst"),
    ("x" * 300 + ".dst", "x" * 120),
    (None, ""),
])
def test_the_file_name_is_only_its_last_part_and_is_never_a_path(given, shown) -> None:
    assert clean_name(given) == shown


# ------------------------------------------------------------------ through the app

def local(app) -> TestClient:
    return TestClient(app, base_url="http://127.0.0.1:8712", client=("127.0.0.1", 50000))


@pytest.fixture
def solo(app):
    return local(app)


def post_file(client: TestClient, data: bytes, name: str = "Logo 7.dst"):
    return client.post("/api/design-file", params={"name": name}, content=data,
                       headers={"Content-Type": "application/octet-stream"})


def test_the_page_reads_a_file_and_nothing_is_kept(solo, tmp_path: Path) -> None:
    db = tmp_path / "test.sqlite"
    engine = create_engine(f"sqlite:///{db}")

    def counts() -> dict:
        with engine.connect() as c:
            return {t: c.execute(text(f'SELECT COUNT(*) FROM "{t}"')).scalar() for t in inspect(engine).get_table_names()}

    before_files, before_rows = sorted(os.listdir(tmp_path)), counts()
    data, expected = logo([40, 30, 47])
    r = post_file(solo, data)
    assert r.status_code == 200, r.text
    assert r.json() == {"name": "Logo 7.dst", "format": "DST", **expected}
    assert sorted(os.listdir(tmp_path)) == before_files and counts() == before_rows


@pytest.mark.parametrize("data,name,status,code", [
    (b"\x89PNG" + b"\x00" * 600, "picture.png", 422, "not_dst"),
    (b"", "a.dst", 422, "empty_file"),
])
def test_a_bad_file_gets_a_message_that_names_why(solo, data, name, status, code) -> None:
    r = post_file(solo, data, name)
    assert r.status_code == status and r.json()["detail"]["error"] == code
    assert r.json()["detail"]["field"] == "design_file"


def test_a_file_over_the_limit_is_refused_before_it_is_read(solo) -> None:
    r = post_file(solo, b"LA:" + b"\x00" * designfile.MAX_BYTES)
    assert r.status_code == 413 and r.json()["detail"] == designfile.too_large()

    def chunks():  # no length given: the route counts as it reads
        for _ in range(designfile.MAX_BYTES // 100_000 + 1):
            yield b"\x00" * 100_000

    r = solo.post("/api/design-file", params={"name": "big.dst"}, content=chunks(),
                  headers={"Content-Type": "application/octet-stream"})
    assert r.status_code == 413 and r.json()["detail"] == designfile.too_large()


def test_every_role_that_runs_a_job_can_read_a_file_and_a_reader_cannot(app) -> None:
    from test_api import team
    clients = team(app)
    data, _ = logo([20, 20])
    for role in ("creator", "poweruser", "admin"):
        assert post_file(clients[role], data).status_code == 200
    r = post_file(clients["reader"], data)
    assert r.status_code == 403 and r.json()["detail"]["role"] == "creator"


def file_job(solo, blocks=(4000, 3000, 3000)) -> tuple[dict, dict]:
    """A job whose logo came from a file: the file's numbers in the inputs, the file beside them."""
    # 10,000 stitches need a bigger grid than the default
    data, _ = logo(list(blocks), width=2000, height=2000, step=20)
    read = post_file(solo, data).json()
    job = {"stitches": read["stitches"], "colors": read["colors"], "trims": read["trims"], "quantity": 1500,
           "machine_id": "machine-2", "design_file": read}
    return job, read


def test_a_run_says_which_logo_inputs_came_from_the_file(solo) -> None:
    job, read = file_job(solo)
    assert (read["stitches"], read["colors"], read["trims"]) == (10_000, 3, 3)
    out = solo.post("/api/preview", json={"inputs": job}).json()["output"]
    assert out["from_file"] == ["stitches", "colors", "trims"]
    assert out["inputs_used"]["design_file"]["name"] == "Logo 7.dst"
    # the file changes nothing in the math: the same numbers typed give the same answer
    typed = {k: v for k, v in job.items() if k != "design_file"}
    plain = solo.post("/api/preview", json={"inputs": typed}).json()["output"]
    assert plain["from_file"] == [] and plain["inputs_used"]["design_file"] is None
    assert plain["machine"] == out["machine"] and plain["needle"] == out["needle"]
    # a name sent straight to the run is cleaned the way the reader cleans it
    named = solo.post("/api/preview", json={"inputs": {**job, "design_file": {**read, "name": "../x/Logo.dst"}}})
    assert named.json()["output"]["inputs_used"]["design_file"]["name"] == "Logo.dst"


def test_a_number_typed_over_the_file_is_typed_and_an_empty_one_is_a_default(solo) -> None:
    job, _ = file_job(solo)
    out = solo.post("/api/preview", json={"inputs": {**job, "colors": 4}}).json()["output"]
    assert out["from_file"] == ["stitches", "trims"]
    no_trims = {k: v for k, v in job.items() if k != "trims"}
    out = solo.post("/api/preview", json={"inputs": no_trims}).json()["output"]
    assert out["from_file"] == ["stitches", "colors"] and "trims" in out["defaults_used"]


@pytest.mark.parametrize("change", [
    {"format": "PES"}, {"stitches": -1}, {"stitches": True}, {"colors": 2.5}, {"width_mm": 20_000},
    {"width_mm": "wide"}, {"stitches_per_color": [0]}, {"stitches_per_color": "3"}, {"name": "x" * 121},
    {"extra": 1},
])
def test_a_design_file_that_is_not_what_the_page_read_is_refused(solo, change) -> None:
    job, read = file_job(solo)
    r = solo.post("/api/preview", json={"inputs": {**job, "design_file": {**read, **change}}})
    assert r.status_code == 422 and r.json()["detail"]["error"] == "not_a_design_file"


@pytest.mark.parametrize("bad", ["not a file", ["a list"], {"name": "x.dst"}])
def test_a_design_file_of_the_wrong_shape_is_refused(solo, bad) -> None:
    job, _ = file_job(solo)
    r = solo.post("/api/preview", json={"inputs": {**job, "design_file": bad}})
    assert r.status_code == 422 and r.json()["detail"]["error"] == "not_a_design_file"


def test_the_file_and_its_marks_reach_every_export_and_the_last_inputs(solo) -> None:
    job, _ = file_job(solo)
    job["colors"] = 4  # typed over the file
    view = solo.post("/api/calculate", json={"name": "From a file", "inputs": job}).json()
    base = f"/api/results/{view['id']}/export"
    rows = list(csv.reader(io.StringIO(solo.get(f"{base}/csv").content.decode("utf-8-sig"))))
    assert ["Design file", "Logo 7.dst · 7.87 x 7.80 in"] in rows
    assert ["Read from the design file", "Stitch count per logo 10,000, Trims 3"] in rows
    # the number typed over the file's says so, with the file's own number beside it
    assert ["Typed over the design file", "Colors 4 (file 3)"] in rows
    metric = list(csv.reader(io.StringIO(solo.get(f"{base}/csv?units=metric&lang=es").content.decode("utf-8-sig"))))
    assert ["Archivo del diseño", "Logo 7.dst · 200.0 x 198.0 mm"] in metric
    assert ["Escrito sobre el archivo del diseño", "Colores 4 (archivo 3)"] in metric
    book = load_workbook(io.BytesIO(solo.get(f"{base}/xlsx").content))
    sources = {row[1]: row[5] for row in book["Inputs"].iter_rows(values_only=True) if row[1] and row[5]}
    assert (sources["Stitches per logo"], sources["Colors"], sources["Trims"]) == (
        "from the design file", "typed over the design file's 3", "from the design file")
    es_book = load_workbook(io.BytesIO(solo.get(f"{base}/xlsx?lang=es").content))
    es_sources = {row[2]: row[5] for row in es_book["Entradas"].iter_rows(values_only=True) if row[2] and row[5]}
    assert es_sources["colors"] == "escrito sobre el 3 del archivo del diseño"
    marks = {row[1]: (row[2], row[4]) for row in book["Logo and order"].iter_rows(values_only=True) if row[1]}
    assert marks["Design file"] == ("Logo 7.dst", None)
    assert marks["Design size"] == ("7.87 x 7.80 in", None)
    assert (marks["Stitch count per logo"][1], marks["Colors"][1], marks["Trims"][1]) == (
        "from file", "typed over the file's 3", "from file")
    pdf = pdf_text(solo.get(f"{base}/pdf").content)
    lines = pdf.splitlines()
    # the file's name and its size (number and unit on one line), each its own condition
    at = lines.index("Design file")
    assert lines[at:at + 4] == ["Design file", "Logo 7.dst", "Design size", "7.87 x 7.80 in"]
    # each logo input carries its mark: from the file, or typed over it
    # (the PDF's text runs label, value, mark: the line two after a condition's label is its mark)
    at = lines.index("Stitch count per logo")
    assert lines[at:at + 9] == ["Stitch count per logo", "10,000", "from file", "Colors", "4", "typed over the file's 3",
                                "Trims", "3", "from file"]
    es = pdf_text(solo.get(f"{base}/pdf?lang=es").content).splitlines()
    at = es.index("Colores")
    assert es[at:at + 3] == ["Colores", "4", "escrito sobre el 3 del archivo"]
    hand = solo.get(f"{base}/json").json()
    assert "Read from the design file Logo 7.dst: Stitch count per logo 10,000, Trims 3" in hand["flags"]
    assert "Typed over the design file: Colors 4 (file 3)" in hand["flags"]
    shown = solo.get(f"/api/results/{view['id']}").json()["output"]
    assert shown["from_file"] == ["stitches", "trims"] and shown["typed_over_file"] == ["colors"]
    assert solo.get("/api/last-inputs").json()["inputs"]["design_file"]["name"] == "Logo 7.dst"


def test_a_long_file_name_keeps_the_design_size_and_its_unit_on_one_line_in_the_pdf(solo) -> None:
    job, read = file_job(solo)
    long_name = "A made-up logo with a very long file name for the report check, rev 12.dst"
    view = solo.post("/api/calculate", json={"inputs": {**job, "design_file": {**read, "name": long_name}}}).json()
    for lang, size in (("en", "7.87 x 7.80 in"), ("es", "7.87 x 7.80 in")):
        lines = pdf_text(solo.get(f"/api/results/{view['id']}/export/pdf?lang={lang}").content).splitlines()
        assert size in lines, f"{lang}: the size is not one line of its own"
    metric = pdf_text(solo.get(f"/api/results/{view['id']}/export/pdf?units=metric").content).splitlines()
    assert "200.0 x 198.0 mm" in metric
