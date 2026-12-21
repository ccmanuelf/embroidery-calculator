"""Estimating a logo's stitches from a picture: what the reader measures, the range it gives, what it refuses, and how
the estimate and its marks reach the result, the math and every export.

Every picture here is drawn in the test with Pillow from made-up shapes: no real logo is in this repository.
"""

import csv
import io
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pdftext import pdf_text
from PIL import Image, ImageDraw
from sqlalchemy import create_engine, inspect, text

from app import mathview, picture
from app.db import PICTURE_SETTINGS, SettingsVersion, latest_settings, make_sessionmaker
from app.defaults import default_values
from app.picture import PictureError, estimate, read_picture

SETTINGS = default_values()


def three_shapes(mode: str = "RGBA") -> Image.Image:
    """A made-up logo on a picture of 200 x 100 pixels, on a transparent (or white) ground: a red block of 100 x 60
    pixels, a green bar 10 pixels wide and 80 tall, and a blue line 2 pixels wide running from row 10 to the bottom edge
    (90 tall). The artwork spans columns 10 to 149 and rows 10 to 99: 140 x 90 pixels, with a margin left and above."""
    ground = (0, 0, 0, 0) if mode == "RGBA" else (255, 255, 255)
    image = Image.new(mode, (200, 100), ground)
    draw = ImageDraw.Draw(image)
    draw.rectangle([10, 10, 109, 69], fill=(200, 0, 0))
    draw.rectangle([140, 10, 149, 89], fill=(0, 150, 0))
    draw.rectangle([120, 10, 121, 99], fill=(0, 0, 200))
    return image


def encoded(image: Image.Image, fmt: str = "PNG", **options) -> bytes:
    out = io.BytesIO()
    image.save(out, fmt, **options)
    return out.getvalue()


def sized(read: dict, mm: float, side: str = "width") -> dict:
    return {**read, "size_side": side, "size_mm": mm}


# ------------------------------------------------------------------ the reader and the estimate

def test_the_known_answer_worked_by_hand_from_the_three_shapes() -> None:
    # SPEC, Known-answer checks. Pixels and pixel edges: the block 100 x 60 = 6,000 and 2 x (100 + 60) = 320; the bar
    # 10 x 80 = 800 and 2 x (10 + 80) = 180; the line 2 x 90 = 180 and 2 x (2 + 90) = 184.
    read = read_picture(encoded(three_shapes()), "made-up logo.png")
    assert read["background"] == "transparent" and (read["width_px"], read["height_px"]) == (140, 90)
    assert (read["source_width_px"], read["source_height_px"]) == (200, 100)
    assert (read["artwork_width_px"], read["artwork_height_px"]) == (140, 90)
    assert [(r["color"], r["pixels"], r["edges"]) for r in read["regions"]] == [
        ("#c80000", 6000, 320), ("#009600", 800, 180), ("#0000c8", 180, 184)]
    # 70 mm across the artwork's 140 pixels: 0.5 mm a pixel; 90 pixels high, 45 mm. With a blend of 50%, a running
    # line blends into a satin from 1 x 0.5 = 0.5 mm to 1 x 1.5 = 1.5 mm, a satin into a fill from 5 mm to 15 mm.
    # Block: 1,500 mm², outline 160 mm, stroke 2 x 1,500 / 160 = 18.75 mm, past 15 mm: a fill, 15 cm² x 110 = 1,650 to
    # x 310 = 4,650. Bar: 200 mm², 90 mm, 4.44 mm, between 1.5 and 5 mm: a satin column 45 mm long, 4.5 cm x 44 = 198
    # to x 90 = 405. Line: 45 mm², 92 mm, 0.98 mm, in the first blend: share of satin (0.98 - 0.5) / (1.5 - 0.5) =
    # 0.48; 46 mm long, so 0.52 x (4.6 x 10) + 0.48 x (4.6 x 44) = 23.92 + 97.152 = 121.072, shown 121, to
    # 0.52 x (4.6 x 16) + 0.48 x (4.6 x 90) = 38.272 + 198.72 = 236.992, shown 237.
    # Whole logo 1,969 to 5,292, middle 3,630.5, shown 3,631; 3 colors.
    est = estimate(picture.check_picture(sized(read, 70)), SETTINGS)
    assert est["scale_mm_per_px"] == 0.5 and (est["width_mm"], est["height_mm"]) == (70.0, 45.0)
    assert est["bands"] == {"line_satin": [0.5, 1.5], "satin_fill": [5.0, 15.0]}
    assert [(r["area_mm2"], r["outline_mm"], r["stroke_mm"], r["auto_type"], r["share"], r["low"], r["high"])
            for r in est["regions"]] == [(1500.0, 160.0, 18.75, "fill", None, 1650, 4650),
                                         (200.0, 90.0, 4.44, "satin", None, 198, 405),
                                         (45.0, 92.0, 0.98, "line_satin", 0.48, 121, 237)]
    assert (est["low"], est["high"], est["middle"], est["colors"]) == (1969, 5292, 3631, 3)


def test_the_other_side_typed_gives_the_same_scale() -> None:
    read = read_picture(encoded(three_shapes()), "a.png")
    by_width = estimate(picture.check_picture(sized(read, 70)), SETTINGS)
    by_height = estimate(picture.check_picture(sized(read, 45, "height")), SETTINGS)
    assert by_width == by_height


def test_a_region_type_the_person_picks_replaces_the_one_the_width_gave() -> None:
    read = read_picture(encoded(three_shapes()), "a.png")
    regions = [{**read["regions"][0], "type": "satin"}, {**read["regions"][1], "type": "ignore"}, read["regions"][2]]
    est = estimate(picture.check_picture({**sized(read, 70), "regions": regions}), SETTINGS)
    # the block counted as a satin column along half its 160 mm outline: 8 cm x 44 = 352 to x 90 = 720; a type the
    # person picks is counted whole, with no blend
    assert [(r["auto_type"], r["used_type"], r["share"], r["low"], r["high"]) for r in est["regions"]] == [
        ("fill", "satin", None, 352, 720), ("satin", "ignore", None, 0, 0), ("line_satin", "line_satin", 0.48, 121, 237)]
    assert (est["low"], est["high"], est["middle"], est["colors"]) == (473, 957, 715, 2)


def test_a_white_ground_is_found_along_the_edge_and_a_jpeg_finds_the_same_regions() -> None:
    plain = read_picture(encoded(three_shapes("RGB")), "a.png")
    assert plain["background"] == "#ffffff"
    assert [(r["pixels"], r["edges"]) for r in plain["regions"]] == [(6000, 320), (800, 180), (180, 184)]
    jpeg = read_picture(encoded(three_shapes("RGB"), "JPEG", quality=90), "a.jpg")
    assert jpeg["format"] == "JPEG" and len(jpeg["regions"]) == 3
    # JPEG blurs the edges a little; the areas stay within 2% of the drawn shapes
    for region, drawn in zip(jpeg["regions"], (6000, 800, 180)):
        assert abs(region["pixels"] - drawn) <= 0.02 * drawn


def test_a_large_picture_is_measured_at_the_work_size_and_keeps_its_own_size_beside() -> None:
    image = Image.new("RGB", (3000, 1500), "white")
    ImageDraw.Draw(image).rectangle([300, 300, 2699, 1199], fill=(20, 20, 20))
    read = read_picture(encoded(image), "big.png")
    # the block is 2,400 x 900 of 3,000 x 1,500: measured at 960 x 360 of 1,200 x 600, and trimmed to the block
    assert (read["width_px"], read["height_px"]) == (960, 360)
    assert (read["source_width_px"], read["source_height_px"]) == (3000, 1500)
    assert (read["artwork_width_px"], read["artwork_height_px"]) == (2400, 900)
    assert [(r["pixels"], r["edges"]) for r in read["regions"]] == [(960 * 360, 2 * (960 + 360))]


def test_specks_and_soft_edges_join_a_kept_color_and_a_logo_keeps_at_most_twelve() -> None:
    image = Image.new("RGB", (400, 400), "white")
    draw = ImageDraw.Draw(image)
    # sixteen colors at least 128 apart, none of them the white ground
    colors = [(r, g, b) for r in (0, 128, 255) for g in (0, 128, 255) for b in (0, 128, 255)][:16]
    for k, fill in enumerate(colors):
        x, y = (k % 4) * 100, (k // 4) * 100
        draw.rectangle([x + 10, y + 10, x + 89, y + 89], fill=fill)
    draw.point((5, 5), fill=(10, 200, 10))  # a speck
    read = read_picture(encoded(image), "many.png")
    assert len(read["regions"]) == picture.MAX_REGIONS
    assert sum(r["pixels"] for r in read["regions"]) >= 16 * 80 * 80 - 6400


def test_a_margin_around_the_logo_is_not_part_of_its_size() -> None:
    # the same three shapes with no margin, and with a wide one on a larger picture, read the same logo
    tight = Image.new("RGBA", (140, 90), (0, 0, 0, 0))
    tight.paste(three_shapes().crop((10, 10, 150, 100)), (0, 0))
    wide = Image.new("RGBA", (600, 400), (0, 0, 0, 0))
    wide.paste(three_shapes(), (150, 120))
    reads = [read_picture(encoded(image), "a.png") for image in (three_shapes(), tight, wide)]
    for read in reads:
        assert (read["width_px"], read["height_px"], read["artwork_width_px"], read["artwork_height_px"]) == (
            140, 90, 140, 90)
        assert read["regions"] == reads[0]["regions"]
    assert [(r["source_width_px"], r["source_height_px"]) for r in reads] == [(200, 100), (140, 90), (600, 400)]
    # the same 70 mm typed gives the same estimate, whatever the margin
    estimates = [estimate(picture.check_picture(sized(read, 70)), SETTINGS) for read in reads]
    assert estimates[0] == estimates[1] == estimates[2]


def test_a_sliver_of_blended_color_joins_the_region_it_touches_and_one_touching_nothing_is_dropped() -> None:
    # A red block with a 1-pixel rim of a darker red around it (as a drawing program leaves along an edge), a blue line
    # 2 pixels wide, and a cyan diagonal 1 pixel wide touching no other color. Each is far enough from the others in
    # color and big enough to start as a region of its own.
    image = Image.new("RGBA", (300, 150), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rectangle([19, 19, 120, 80], fill=(120, 60, 60))
    draw.rectangle([20, 20, 119, 79], fill=(200, 0, 0))
    draw.rectangle([140, 20, 141, 109], fill=(0, 0, 200))
    draw.line([(200, 10), (299, 109)], fill=(0, 200, 200), width=1)
    read = read_picture(encoded(image), "a.png")
    # the rim (2 x 324 / 648 = 1 pixel wide on average) joins the block: 102 x 62 pixels; the blue line, 2 x 180 / 184
    # = 1.96 pixels wide, stays; the diagonal (0.5 pixels wide) touches only the background and is left out, so the
    # artwork is the block and the line: columns 19 to 141, rows 19 to 109
    assert [(r["color"], r["pixels"], r["edges"]) for r in read["regions"]] == [
        ("#c80000", 102 * 62, 2 * (102 + 62)), ("#0000c8", 180, 184)]
    assert (read["width_px"], read["height_px"]) == (123, 91)


def test_a_logo_drawn_only_in_thin_lines_keeps_them() -> None:
    # two lines 1 pixel wide, a diagonal and a level one, apart: each is thinner than a sliver, but with no wider region
    # left they are the logo, not edges to fold away
    image = Image.new("RGBA", (200, 120), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.line([(10, 10), (109, 109)], fill=(0, 0, 200), width=1)
    draw.line([(130, 60), (189, 60)], fill=(200, 0, 0), width=1)
    read = read_picture(encoded(image), "a.png")
    assert [(r["color"], r["pixels"]) for r in read["regions"]] == [("#0000c8", 100), ("#c80000", 60)]
    assert (read["width_px"], read["height_px"]) == (180, 100)


def one_shape(width: int, height: int) -> dict:
    image = Image.new("RGBA", (width + 20, height + 20), (0, 0, 0, 0))
    ImageDraw.Draw(image).rectangle([10, 10, 9 + width, 9 + height], fill=(30, 30, 30))
    return read_picture(encoded(image), "a.png")


@pytest.mark.parametrize("width", [4, 40])
def test_a_small_change_of_size_never_jumps_a_region_from_one_count_to_another(width) -> None:
    # A line 4 pixels wide crosses the 1 mm limit as the logo grows, a bar 40 wide the 10 mm one. Grown 1% at a time
    # from 20 mm to 1.5 m tall: with no blend the count jumps over 3 times at the limit; with the 50% blend no 1% step
    # moves it by 10% or more.
    read = one_shape(width, 400)
    worst = {}
    for blend in (0, 50):
        settings = {**SETTINGS, "picture_blend_percent": blend}
        middles, mm = [], 20.0
        while mm < 1500:
            middles.append(estimate(picture.check_picture(sized(read, round(mm, 1), "height")), settings)["middle"])
            mm *= 1.01
        worst[blend] = max(b / a for a, b in zip(middles, middles[1:]))
    assert worst[0] > 3 and worst[50] < 1.1


def test_with_no_blend_a_region_takes_one_type_or_the_other() -> None:
    read = read_picture(encoded(three_shapes()), "a.png")
    est = estimate(picture.check_picture(sized(read, 70)), {**SETTINGS, "picture_blend_percent": 0})
    # the line, 0.98 mm, is a running line: 4.6 cm x 10 = 46 to x 16 = 73.6, shown 74
    assert est["bands"] == {"line_satin": [1.0, 1.0], "satin_fill": [10.0, 10.0]}
    assert [(r["auto_type"], r["share"], r["low"], r["high"]) for r in est["regions"]] == [
        ("fill", None, 1650, 4650), ("satin", None, 198, 405), ("line", None, 46, 74)]
    assert (est["low"], est["high"], est["middle"]) == (1894, 5129, 3512)


@pytest.mark.parametrize("data,name,code", [
    (b"", "a.png", "empty_file"),
    (b"not a picture at all", "a.png", "not_a_picture"),
    (encoded(three_shapes()), "a.gif", "not_a_picture"),
    (encoded(three_shapes("RGB"), "BMP"), "a.png", "not_a_picture"),
    (encoded(three_shapes())[:-40], "a.png", "picture_cut_short"),
    (encoded(Image.new("RGB", (50, 50), "white")), "blank.png", "no_logo"),
    (encoded(Image.new("RGBA", (50, 50), (0, 0, 0, 0))), "clear.png", "no_logo"),
])
def test_a_file_that_is_not_a_logo_picture_is_refused_by_name(data, name, code) -> None:
    with pytest.raises(PictureError) as err:
        read_picture(data, name)
    assert err.value.code == code


@pytest.mark.parametrize("size", [(8000, 6000), (20000, 10000)])
def test_a_picture_with_too_many_pixels_is_refused_before_it_is_decoded(size) -> None:
    # 48 million pixels is past the app's own limit; 200 million is past Pillow's, which refuses it at the header
    wide = encoded(Image.new("1", size, 1))
    assert len(wide) < picture.MAX_BYTES
    with pytest.raises(PictureError) as err:
        read_picture(wide, "wide.png")
    assert err.value.code == "too_many_pixels"


def test_a_size_too_small_to_measure_is_refused_by_name_and_no_saved_result_is_left_unreadable(app) -> None:
    solo = local(app)
    job, _ = picture_job(solo)
    tiny = {**job["picture"], "size_mm": 0.001}
    r = solo.post("/api/picture/estimate", json={"picture": tiny})
    assert r.status_code == 422 and r.json()["detail"]["error"] == "picture_size_too_small"
    before = len(solo.get("/api/results").json())
    r = solo.post("/api/calculate", json={"inputs": {**job, "picture": tiny}})
    assert r.status_code == 422 and r.json()["detail"] == {"error": "picture_size_too_small", "field": "picture",
                                                           "params": {}}
    assert len(solo.get("/api/results").json()) == before


def test_a_middle_that_falls_on_a_half_rounds_up_as_the_spreadsheet_does(solo) -> None:
    # the bar left out: 3,752 + 10,357 = 14,109 at 4 in wide, so the middle is 7,054.5, shown 7,055
    job, _ = picture_job(solo, 101.6)
    regions = [job["picture"]["regions"][0], {**job["picture"]["regions"][1], "type": "ignore"},
               job["picture"]["regions"][2]]
    pic = {**job["picture"], "regions": regions}
    est = solo.post("/api/picture/estimate", json={"picture": pic}).json()
    assert (est["low"], est["high"], est["middle"]) == (3752, 10357, 7055)
    view = solo.post("/api/calculate", json={"inputs": {**job, "picture": pic, "stitches": 7055, "colors": 2}}).json()
    assert view["output"]["from_picture"] == ["stitches", "colors"]
    book = load_workbook(io.BytesIO(solo.get(f"/api/results/{view['id']}/export/xlsx").content), data_only=True)
    cached = {row[2]: row[3] for row in book["Math"].iter_rows(values_only=True) if row[2]}
    assert cached["pic_middle"] == 7055
    # at 4 in the bar is a satin blending into a fill and the line a running line blending into a satin: every
    # formula of both blends lands on the estimate
    full = solo.post("/api/preview", json={"inputs": job}).json()
    formulas = {f["code"]: f for f in full["math"][0]["formulas"]}
    assert (formulas["satin_fill_from"]["value"], formulas["pic_share_2"]["value"], formulas["pic_share_3"]["value"]) \
        == (5.0, 0.145, 0.92)
    for f in formulas.values():
        assert f["value"] == mathview.shown(f["exact"], f["decimals"]), f["code"]


@pytest.mark.parametrize("change,code", [
    ({"size_mm": None}, "picture_size_needed"), ({"size_mm": 0}, "picture_size_needed"),
    ({"size_mm": -3}, "picture_size_needed"), ({"size_mm": "wide"}, "picture_size_needed"),
    ({"size_mm": 20_000}, "picture_size_too_big"), ({"size_side": "depth"}, "not_a_choice"),
    ({"format": "GIF"}, "not_a_picture_estimate"), ({"width_px": 5000}, "not_a_picture_estimate"),
    ({"regions": []}, "not_a_picture_estimate"), ({"extra": 1}, "not_a_picture_estimate"),
    ({"background": "red"}, "not_a_picture_estimate"), ({"artwork_width_px": 201}, "not_a_picture_estimate"),
    ({"artwork_height_px": 0}, "not_a_picture_estimate"),
])
def test_a_picture_that_is_not_what_the_reader_gave_is_refused(change, code) -> None:
    read = sized(read_picture(encoded(three_shapes()), "a.png"), 70)
    with pytest.raises(PictureError) as err:
        picture.check_picture({**read, **change})
    assert err.value.code == code


@pytest.mark.parametrize("region", [
    {"color": "red", "pixels": 1, "edges": 4, "type": "auto"},
    {"color": "#ff0000", "pixels": 0, "edges": 4, "type": "auto"},
    {"color": "#ff0000", "pixels": 1, "edges": 4, "type": "applique"},
    {"color": "#ff0000", "pixels": True, "edges": 4, "type": "auto"},
])
def test_a_region_of_the_wrong_shape_is_refused(region) -> None:
    read = sized(read_picture(encoded(three_shapes()), "a.png"), 70)
    with pytest.raises(PictureError) as err:
        picture.check_picture({**read, "regions": [region]})
    assert err.value.code == "not_a_picture_estimate"


# ------------------------------------------------------------------ through the app

def local(app) -> TestClient:
    return TestClient(app, base_url="http://127.0.0.1:8712", client=("127.0.0.1", 50000))


@pytest.fixture
def solo(app):
    return local(app)


def post_picture(client: TestClient, data: bytes, name: str = "Logo 7.png"):
    return client.post("/api/picture", params={"name": name}, content=data,
                       headers={"Content-Type": "application/octet-stream"})


def test_the_page_reads_a_picture_and_nothing_is_kept(solo, tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'test.sqlite'}")

    def counts() -> dict:
        with engine.connect() as c:
            return {t: c.execute(text(f'SELECT COUNT(*) FROM "{t}"')).scalar() for t in inspect(engine).get_table_names()}

    before_files, before_rows = sorted(os.listdir(tmp_path)), counts()
    r = post_picture(solo, encoded(three_shapes()))
    assert r.status_code == 200, r.text
    assert r.json() == read_picture(encoded(three_shapes()), "Logo 7.png")
    assert sorted(os.listdir(tmp_path)) == before_files and counts() == before_rows


def test_a_bad_picture_gets_a_message_that_names_why(solo) -> None:
    r = post_picture(solo, b"plain text", "notes.png")
    assert r.status_code == 422 and r.json()["detail"] == {"error": "not_a_picture", "field": "picture", "params": {}}


def test_a_picture_over_the_limit_is_refused_before_it_is_read(solo) -> None:
    r = post_picture(solo, b"\x00" * (picture.MAX_BYTES + 1))
    assert r.status_code == 413 and r.json()["detail"] == picture.too_large()

    def chunks():  # no length given: the route counts as it reads
        for _ in range(picture.MAX_BYTES // 1_000_000 + 1):
            yield b"\x00" * 1_000_000

    r = solo.post("/api/picture", params={"name": "big.png"}, content=chunks(),
                  headers={"Content-Type": "application/octet-stream"})
    assert r.status_code == 413 and r.json()["detail"] == picture.too_large()
    # a picture between the general request limit and its own is read: the three shapes, stored without compression
    big = three_shapes().resize((1000, 500), Image.Resampling.NEAREST)
    data = encoded(big, compress_level=0)
    assert 1_000_000 < len(data) < picture.MAX_BYTES
    r = post_picture(solo, data)
    assert r.status_code == 200, r.text
    assert len(r.json()["regions"]) == 3


def test_every_role_that_runs_a_job_can_read_a_picture_and_a_reader_cannot(app) -> None:
    from test_api import team
    clients = team(app)
    data = encoded(three_shapes())
    for role in ("creator", "poweruser", "admin"):
        assert post_picture(clients[role], data).status_code == 200
    r = post_picture(clients["reader"], data)
    assert r.status_code == 403 and r.json()["detail"]["role"] == "creator"


def picture_job(solo, mm: float = 70) -> tuple[dict, dict]:
    """A job whose logo came from a picture: the estimate's middle and colors in the inputs, the picture beside them."""
    read = sized(post_picture(solo, encoded(three_shapes())).json(), mm)
    est = solo.post("/api/picture/estimate", json={"picture": read}).json()
    job = {"stitches": est["middle"], "colors": est["colors"], "quantity": 1500, "machine_id": "machine-2",
           "picture": read}
    return job, est


def test_the_estimate_route_answers_what_the_run_works_out(solo) -> None:
    job, est = picture_job(solo)
    assert (est["low"], est["high"], est["middle"], est["colors"]) == (1969, 5292, 3631, 3)
    out = solo.post("/api/preview", json={"inputs": job}).json()["output"]
    assert out["picture"] == est
    assert out["from_picture"] == ["stitches", "colors"] and out["typed_over_picture"] == []
    # the picture changes nothing in the math: the same numbers typed give the same answer
    plain = solo.post("/api/preview", json={"inputs": {k: v for k, v in job.items() if k != "picture"}}).json()["output"]
    assert plain["picture"] is None and plain["from_picture"] == []
    assert plain["machine"] == out["machine"] and plain["needle"] == out["needle"]


def test_a_one_run_density_moves_the_estimate_and_only_a_poweruser_may_send_one(app) -> None:
    from test_api import team
    clients = team(app)
    read = sized(post_picture(clients["poweruser"], encoded(three_shapes())).json(), 70)
    one = {"picture": read, "one_run": {"picture_fill_high": 200}}
    est = clients["poweruser"].post("/api/picture/estimate", json=one).json()
    assert est["regions"][0]["high"] == 3000 and est["high"] == 3642
    r = clients["creator"].post("/api/picture/estimate", json=one)
    assert r.status_code == 403 and r.json()["detail"]["role"] == "poweruser"
    r = clients["reader"].post("/api/picture/estimate", json={"picture": read})
    assert r.status_code == 403


def test_a_number_typed_over_the_estimate_is_typed(solo) -> None:
    job, _ = picture_job(solo)
    out = solo.post("/api/preview", json={"inputs": {**job, "stitches": 4000}}).json()["output"]
    assert out["from_picture"] == ["colors"] and out["typed_over_picture"] == ["stitches"]


def test_a_job_has_one_logo_source(solo) -> None:
    job, _ = picture_job(solo)
    from test_designfile import hand_built
    dst = solo.post("/api/design-file", params={"name": "x.dst"}, content=hand_built(),
                    headers={"Content-Type": "application/octet-stream"}).json()
    r = solo.post("/api/preview", json={"inputs": {**job, "design_file": dst}})
    assert r.status_code == 422 and r.json()["detail"] == {"error": "one_logo_source", "field": "picture", "params": {}}


def test_a_picture_with_no_size_stops_the_run_and_names_the_picture(solo) -> None:
    job, _ = picture_job(solo)
    r = solo.post("/api/preview", json={"inputs": {**job, "picture": {**job["picture"], "size_mm": None}}})
    assert r.status_code == 422 and r.json()["detail"]["error"] == "picture_size_needed"
    assert r.json()["detail"]["field"] == "picture"


def test_every_formula_of_the_picture_step_lands_on_the_estimate(solo) -> None:
    job, est = picture_job(solo)
    view = solo.post("/api/preview", json={"inputs": job, "name": "x"}).json()
    step = view["math"][0]
    assert step["key"] == "picture" and step["result"] == "3631 stitches"
    values = {f["code"]: f["value"] for f in step["formulas"]}
    assert values["pic_scale"] == 0.5 and values["pic_low_total"] == 1969 and values["pic_high_total"] == 5292
    assert (values["pic_low_1"], values["pic_high_3"], values["pic_stroke_2"]) == (1650, 237, 4.44)
    # the band the line falls in is shown once, then the line's share of satin
    assert (values["line_satin_from"], values["line_satin_to"], values["pic_share_3"]) == (0.5, 1.5, 0.48)
    assert "satin_fill_from" not in values
    for f in step["formulas"]:
        assert f["value"] == mathview.shown(f["exact"], f["decimals"]), f["code"]
    texts = [mathview.as_text(f["formula"]) for f in step["formulas"]]
    assert "Stitches, low, region 1 (#c80000), fill = (((Area, region 1 (#c80000) (mm²)) ÷ (mm² per cm²)) × " \
           "(Fill density, low (stitches per cm²)))" in texts
    assert "Running line to satin blend, from (mm) = ((Widest running line (mm)) × ((One) − " \
           "((Blend around each width limit (%)) ÷ (Percent))))" in texts
    assert "Share of the wider type, region 3 (#0000c8) = (((Average stroke width, region 3 (#0000c8) (mm)) − " \
           "(Running line to satin blend, from (mm))) ÷ ((Running line to satin blend, to (mm)) − " \
           "(Running line to satin blend, from (mm))))" in texts
    es = solo.post("/api/preview?lang=es", json={"inputs": job}).json()["math"][0]
    assert es["title"] == "Puntadas estimadas desde la imagen"


def test_the_picture_and_its_marks_reach_every_export_and_the_last_inputs(solo) -> None:
    job, _ = picture_job(solo)
    job["stitches"] = 4000  # typed over the estimate
    view = solo.post("/api/calculate", json={"name": "From a picture", "inputs": job}).json()
    base = f"/api/results/{view['id']}/export"
    rows = list(csv.reader(io.StringIO(solo.get(f"{base}/csv").content.decode("utf-8-sig"))))
    assert ["Logo picture", "Logo 7.png · 2.76 x 1.77 in"] in rows
    assert ["Estimated from the picture", "1,969 to 5,292 stitches, middle 3,631; 3 colors"] in rows
    assert ["From the picture's estimate", "Colors 3"] in rows
    assert ["Typed over the picture's estimate", "Stitch count per logo 4,000 (estimate 3,631)"] in rows
    assert ["Picture region 1 (#c80000)", "fill · 1,650 to 4,650"] in rows
    assert ["Picture region 3 (#0000c8)", "running line to satin, 48% satin · 121 to 237"] in rows
    metric = list(csv.reader(io.StringIO(solo.get(f"{base}/csv?units=metric&lang=es").content.decode("utf-8-sig"))))
    assert ["Imagen del logo", "Logo 7.png · 70.0 x 45.0 mm"] in metric
    assert ["Región 3 de la imagen (#0000c8)", "línea corrida a satín, 48% satín · 121 a 237"] in metric
    assert ["Región 2 de la imagen (#009600)", "satín · 198 a 405"] in metric
    book = load_workbook(io.BytesIO(solo.get(f"{base}/xlsx").content))
    sources = {row[1]: row[5] for row in book["Inputs"].iter_rows(values_only=True) if row[1] and row[5]}
    assert (sources["Stitches per logo"], sources["Colors"]) == (
        "typed over the picture's estimate 3,631", "from the picture's estimate")
    assert sources["Pixels, region 1 (#c80000)"] == "measured on the picture"
    assert sources["Logo width, typed (mm)"] == "typed"
    marks = {row[1]: (row[2], row[4]) for row in book["Logo and order"].iter_rows(values_only=True) if row[1]}
    assert marks["Logo picture"] == ("Logo 7.png", None)
    assert marks["Stitches estimated from the picture"] == ("1,969 to 5,292 stitches, middle 3,631; 3 colors", "estimate")
    assert (marks["Stitch count per logo"][1], marks["Colors"][1]) == ("typed over the estimate's 3,631", "from the picture")
    math_sheet = [row for row in book["Math"].iter_rows(values_only=True) if any(row)]
    assert any(row[0] == "Stitches estimated from the picture" for row in math_sheet)
    pdf = pdf_text(solo.get(f"{base}/pdf").content).splitlines()
    at = pdf.index("Stitch count per logo")
    assert pdf[at:at + 6] == ["Stitch count per logo", "4,000", "typed over the estimate's 3,631", "Colors", "3",
                              "from the picture"]
    assert "Stitches estimated from the picture" in pdf
    hand = solo.get(f"{base}/json").json()
    assert "Estimated from the picture Logo 7.png: 1,969 to 5,292 stitches, middle 3,631; 3 colors" in hand["flags"]
    assert "Typed over the picture's estimate: Stitch count per logo 4,000 (estimate 3,631)" in hand["flags"]
    assert any(f.startswith("Estimated until verified:") and "Fill density, low" in f for f in hand["flags"])
    shown = solo.get(f"/api/results/{view['id']}").json()
    assert shown["output"]["from_picture"] == ["colors"] and shown["output"]["typed_over_picture"] == ["stitches"]
    assert "picture_fill_low" in [s["name"] for s in shown["settings"]]
    assert solo.get("/api/last-inputs").json()["inputs"]["picture"]["name"] == "Logo 7.png"


def test_a_result_without_a_picture_lists_none_of_its_settings(solo) -> None:
    view = solo.post("/api/calculate", json={"inputs": {"stitches": 5000, "colors": 2, "quantity": 100}}).json()
    assert not [s for s in view["settings"] if s["name"].startswith("picture_")]
    hand = solo.get(f"/api/results/{view['id']}/export/json").json()
    assert not any("density" in f for f in hand["flags"])


@pytest.mark.parametrize("change,code,where", [
    ({"picture_fill_low": 400}, "low_above_high", "picture_fill_high"),
    ({"picture_line_max_mm": 10}, "line_not_narrower", "picture_satin_max_mm"),
    # the line's band would end at 3 x 1.8 = 5.4 mm, past the satin's start at 10 x 0.2 = 2 mm
    ({"picture_line_max_mm": 3, "picture_blend_percent": 80}, "blend_bands_overlap", "picture_blend_percent"),
])
def test_densities_and_widths_keep_their_order(solo, change, code, where) -> None:
    r = solo.put("/api/settings", json={"settings": change, "lists": solo.get("/api/settings").json()["lists"]})
    assert r.status_code == 422 and r.json()["detail"]["error"] == code and r.json()["detail"]["field"] == where


def test_the_largest_blend_allowed_is_accepted_with_the_default_widths(solo) -> None:
    lists = solo.get("/api/settings").json()["lists"]
    assert solo.put("/api/settings", json={"settings": {"picture_blend_percent": 80}, "lists": lists}).status_code == 200
    r = solo.put("/api/settings", json={"settings": {"picture_blend_percent": 81}, "lists": lists})
    assert r.status_code == 422 and r.json()["detail"]["field"] == "picture_blend_percent"


def test_settings_saved_before_the_picture_estimate_get_its_settings_in_a_new_version(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'old.sqlite'}"
    factory = make_sessionmaker(url)
    with factory() as db:
        current = latest_settings(db)
        old = {k: v for k, v in current.settings.items() if k not in PICTURE_SETTINGS}
        db.add(SettingsVersion(version=current.version + 1, settings=old, lists=current.lists, saved_by="old"))
        db.commit()
    factory = make_sessionmaker(url)
    with factory() as db:
        latest = latest_settings(db)
        assert latest.saved_by == "upgrade" and all(n in latest.settings for n in PICTURE_SETTINGS)
        assert latest.note == "picture estimate added: stitch densities, stroke widths and blend"


# ------------------------------------------------------------------ the guide's worked example

GUIDE = Path(__file__).resolve().parents[2] / "frontend" / "src" / "guide"
NUMBER = r"([\d,]+)"
GUIDE_WORDS = {
    "en": {"width": r"Logo width \(mm\): ", "pixels": r"Logo width in the picture \(pixels\): ",
           "region": rf"Region (\d+): {NUMBER} pixels, {NUMBER} edges",
           "result": rf"=> Region (\d+): ([\w ]+?)(?:, ([\d.]+)% [\w ]+)?, {NUMBER} to {NUMBER}",
           "whole": rf"=> Whole logo: {NUMBER} to {NUMBER}, middle {NUMBER}"},
    "es": {"width": r"Ancho del logo \(mm\): ", "pixels": r"Ancho del logo en la imagen \(píxeles\): ",
           "region": rf"Región (\d+): {NUMBER} píxeles, {NUMBER} bordes",
           "result": rf"=> Región (\d+): ([\w ]+?)(?:, ([\d.]+)% [\w ]+)?, {NUMBER} a {NUMBER}",
           "whole": rf"=> Todo el logo: {NUMBER} a {NUMBER}, punto medio {NUMBER}"},
}


@pytest.mark.parametrize("lang", ["en", "es"])
def test_the_guides_picture_example_is_what_the_estimate_gives(solo, lang) -> None:
    import re
    text = (GUIDE / f"{lang}.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```picture-example\n(.*?)```", text, flags=re.S)
    assert len(blocks) == 1, f"{lang}: the guide has one picture example"
    w = GUIDE_WORDS[lang]
    n = lambda s: int(s.replace(",", ""))  # noqa: E731
    block = blocks[0]
    width_mm = float(re.search(w["width"] + r"([\d.]+)", block).group(1))
    width_px = n(re.search(w["pixels"] + NUMBER, block).group(1))
    regions = [{"color": "#000000", "pixels": n(p), "edges": n(e), "type": "auto"}
               for _, p, e in re.findall(w["region"], block)]
    assert len(regions) == 3
    read = read_picture(encoded(three_shapes()), "x.png")
    assert width_px == read["width_px"]
    pic = {**read, "regions": regions, "size_side": "width", "size_mm": width_mm}
    est = solo.post("/api/picture/estimate", json={"picture": pic}).json()
    words = {v: k for k, v in mathview.REGION_WORDS[lang].items()}
    found = re.findall(w["result"], block)
    assert len(found) == 3
    for k, kind, share, low, high in found:
        r = est["regions"][int(k) - 1]
        assert (r["used_type"], r["low"], r["high"]) == (words[kind], n(low), n(high)), f"{lang}: region {k}"
        assert (float(share) / 100 if share else None) == r["share"], f"{lang}: region {k}"
    low, high, middle = re.search(w["whole"], block).groups()
    assert (est["low"], est["high"], est["middle"]) == (n(low), n(high), n(middle))
