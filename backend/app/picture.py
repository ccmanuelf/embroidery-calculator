"""Estimating a logo's stitches from a picture of it (SPEC.md, *Estimating from a picture*).

When there is no design file, a JPEG or PNG picture of the logo and its size on the garment give a range of stitches.
The picture is read in memory with Pillow and is not kept: this module writes no file and no database row.

Reading (`read_picture`) measures the picture once, in pixels: it finds the background (the transparent pixels of a
PNG, otherwise the color along the picture's edge), sorts what is left into a few color regions, and counts each
region's pixels and the edges between its pixels and any other pixel. Nothing there depends on the logo's size.

Estimating (`estimate`) turns those counts into stitches for a size the person gives. Each region gets an average
stroke width, 2 x area / outline (a long stroke's width; half the size of a round or square shape), which sorts it as
a running line, a satin column or a fill; the person can change a region's type. A fill is counted by its area, a
satin column or a line by its length (half its outline); each by a low and a high published density, so the answer is
a range. The middle of the range is what fills the stitch count.

Every number below is rounded to the decimals the math view shows (app.mathview), in the same order, so the steps can
be redone by hand and land on the same numbers.
"""

from __future__ import annotations

import io
from collections import Counter

from PIL import Image, ImageChops, ImageFilter, UnidentifiedImageError

from app import designfile, mathview

# The largest picture the app takes, as bytes and as pixels: far past a logo's artwork, and small enough to read fast.
MAX_BYTES = 8_000_000
MAX_PIXELS = 40_000_000
# The picture is measured at no more than this many pixels on its longer side (shrunk by averaging, never enlarged).
WORK_SIDE = 1200
# Colors the picture is first reduced to, then the regions kept: a color under MIN_SHARE of the logo's pixels, or
# closer than CLOSE to a kept color, joins the nearest kept color (or the background, when it is nearest).
PALETTE = 32
MAX_REGIONS = 12
MIN_SHARE = 0.01
CLOSE = 48
# A pixel of a PNG at least half transparent is background.
OPAQUE = 128
FORMATS = ("PNG", "JPEG")
EXTENSIONS = (".png", ".jpg", ".jpeg")
TYPES = ("fill", "satin", "line", "ignore")
SIDES = ("width", "height")
# Decimals each step is rounded to, as the math view shows it.
SCALE_DECIMALS = 6
AREA_DECIMALS = 2
OUTLINE_DECIMALS = 2
STROKE_DECIMALS = 2
SIZE_DECIMALS = 1


class PictureError(ValueError):
    """A file the app cannot read as a logo picture. The code names why; the page says it in words."""

    def __init__(self, code: str, **params):
        self.code = code
        self.params = params
        super().__init__(code)


def too_large() -> dict:
    """The refusal of a picture over MAX_BYTES, the same from the size check before the route and from the route."""
    return {"error": "picture_too_large", "field": "picture", "params": {"maximum_mb": MAX_BYTES // 1_000_000}}


def _hex(rgb) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb[:3])


def _distance(a, b) -> float:
    return sum((x - y) ** 2 for x, y in zip(a[:3], b[:3])) ** 0.5


def _open(data: bytes, name: str) -> Image.Image:
    if not data:
        raise PictureError("empty_file")
    if len(data) > MAX_BYTES:
        raise PictureError("picture_too_large", maximum_mb=MAX_BYTES // 1_000_000)
    if name and not name.lower().endswith(EXTENSIONS):
        raise PictureError("not_a_picture")
    try:
        image = Image.open(io.BytesIO(data), formats=FORMATS)
    except Image.DecompressionBombError:
        # Pillow refuses a header past twice its own pixel limit before this module can count them.
        raise PictureError("too_many_pixels", maximum_mp=MAX_PIXELS // 1_000_000) from None
    except (UnidentifiedImageError, OSError):
        raise PictureError("not_a_picture") from None
    # Checked from the header, before the pixels are decoded.
    if image.width * image.height > MAX_PIXELS:
        raise PictureError("too_many_pixels", maximum_mp=MAX_PIXELS // 1_000_000)
    try:
        image.load()
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise PictureError("picture_cut_short") from None
    return image


def _colors_and_alpha(image: Image.Image) -> tuple[Image.Image, Image.Image | None]:
    """The picture as plain RGB (any transparent part laid on white), with its alpha channel when it has one."""
    has_alpha = image.mode in ("RGBA", "LA", "PA") or (image.mode == "P" and "transparency" in image.info)
    if not has_alpha:
        return image.convert("RGB"), None
    rgba = image.convert("RGBA")
    alpha = rgba.getchannel("A")
    rgb = Image.new("RGB", rgba.size, (255, 255, 255))
    rgb.paste(rgba, mask=alpha)
    return rgb, alpha


def read_picture(data: bytes, name: str | None = None) -> dict:
    """The logo's color regions, measured in pixels, from a JPEG or PNG picture's bytes. Raises PictureError when
    the bytes are not such a picture or it shows no logo apart from its background."""
    shown_name = designfile.clean_name(name)
    image = _open(data, shown_name)
    fmt = image.format
    source_size = image.size
    rgb, alpha = _colors_and_alpha(image)
    image.close()

    longer = max(rgb.size)
    if longer > WORK_SIDE:
        size = (max(1, round(rgb.width * WORK_SIDE / longer)), max(1, round(rgb.height * WORK_SIDE / longer)))
        rgb = rgb.resize(size, Image.Resampling.BOX)
        if alpha is not None:
            alpha = alpha.resize(size, Image.Resampling.BOX)
    if fmt == "JPEG":
        # JPEG's compression leaves a ring of off colors along every edge; a 3 x 3 median takes it out and keeps
        # strokes two pixels wide or more.
        rgb = rgb.filter(ImageFilter.MedianFilter(3))
    width, height = rgb.size

    quantized = rgb.quantize(colors=PALETTE, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    palette = quantized.getpalette()[: 3 * 256]
    color = lambda i: tuple(palette[3 * i: 3 * i + 3])  # noqa: E731
    # The palette index of every pixel, as a plain one-band picture.
    index = Image.frombytes("L", quantized.size, quantized.tobytes())

    if alpha is not None:
        opaque = alpha.point([255 if v >= OPAQUE else 0 for v in range(256)])
        counts = index.histogram(mask=opaque)
        background = None
    else:
        opaque = None
        edge = Counter()
        for x in range(width):
            edge[index.getpixel((x, 0))] += 1
            edge[index.getpixel((x, height - 1))] += 1
        for y in range(height):
            edge[index.getpixel((0, y))] += 1
            edge[index.getpixel((width - 1, y))] += 1
        background = color(edge.most_common(1)[0][0])
        counts = index.histogram()

    # Region 0 is the background; every palette entry joins a kept region, the background, or keeps its own.
    entries = sorted((i for i in range(256) if counts[i]), key=lambda i: -counts[i])
    if background is not None:
        entries = [i for i in entries if _distance(color(i), background) >= CLOSE]
    logo_pixels = sum(counts[i] for i in entries)
    if logo_pixels == 0:
        raise PictureError("no_logo")
    kept: list[int] = []
    join: dict[int, int] = {}
    for i in entries:
        near = min(kept, key=lambda k: _distance(color(i), color(k)), default=None)
        if near is not None and (counts[i] < MIN_SHARE * logo_pixels or _distance(color(i), color(near)) < CLOSE):
            # A small color nearer the background than to any kept color is the background's anti-aliased rim.
            if background is not None and _distance(color(i), background) < _distance(color(i), color(near)):
                continue
            join[i] = near
        else:
            kept.append(i)
    # Past MAX_REGIONS, the smallest kept regions join their nearest larger neighbour.
    totals = {k: counts[k] for k in kept}
    for i, k in join.items():
        totals[k] += counts[i]
    while len(kept) > MAX_REGIONS:
        smallest = min(kept, key=lambda k: totals[k])
        kept.remove(smallest)
        near = min(kept, key=lambda k: _distance(color(smallest), color(k)))
        totals[near] += totals.pop(smallest)
        for i, k in list(join.items()):
            if k == smallest:
                join[i] = near
        join[smallest] = near
    # Largest region first.
    kept.sort(key=lambda k: -totals[k])
    label = {k: n for n, k in enumerate(kept, start=1)}
    for i, k in join.items():
        label[i] = label[k]
    labels = index.point([label.get(i, 0) for i in range(256)])
    if opaque is not None:
        labels = Image.composite(labels, Image.new("L", labels.size, 0), opaque)

    regions = []
    for n, k in enumerate(kept, start=1):
        mask = labels.point([255 if v == n else 0 for v in range(256)])
        pixels = mask.histogram()[255]
        if pixels == 0:
            continue
        # Edges between a region pixel and any other pixel, the picture's border included (a frame of background).
        framed = Image.new("L", (width + 2, height + 2), 0)
        framed.paste(mask, (1, 1))
        across = ImageChops.difference(framed, ImageChops.offset(framed, 1, 0)).histogram()[255]
        down = ImageChops.difference(framed, ImageChops.offset(framed, 0, 1)).histogram()[255]
        regions.append({"color": _hex(color(k)), "pixels": pixels, "edges": across + down, "type": "auto"})
    if not regions:
        raise PictureError("no_logo")
    return {
        "name": shown_name,
        "format": "JPEG" if fmt == "JPEG" else "PNG",
        "width_px": width,
        "height_px": height,
        "source_width_px": source_size[0],
        "source_height_px": source_size[1],
        "background": "transparent" if background is None else _hex(background),
        "regions": regions,
        "size_side": "width",
        "size_mm": None,
    }


# ---------------------------------------------------------------- the estimate

def _round(value: float, decimals: int) -> float:
    """As the math view rounds a shown value: a half away from zero, as the XLSX's ROUND does."""
    return mathview.shown(value, decimals)


def scale(picture: dict) -> float:
    """Millimetres per pixel: the typed side over that side's pixels."""
    pixels = picture["width_px"] if picture["size_side"] == "width" else picture["height_px"]
    return _round(picture["size_mm"] / pixels, SCALE_DECIMALS)


def estimate(picture: dict, settings: dict) -> dict:
    """The stitch range for a checked picture (see check_picture) at its typed size, with the settings' densities.
    Each region carries its area, outline, stroke width, the type it would take by itself, the type used, and its low
    and high stitches."""
    s = scale(picture)
    line_max, satin_max = settings["picture_line_max_mm"], settings["picture_satin_max_mm"]
    density = {
        "fill": (settings["picture_fill_low"], settings["picture_fill_high"]),
        "satin": (settings["picture_satin_low"], settings["picture_satin_high"]),
        "line": (settings["picture_line_low"], settings["picture_line_high"]),
    }
    regions = []
    for r in picture["regions"]:
        area = _round(1.0 * r["pixels"] * s * s, AREA_DECIMALS)
        outline = _round(1.0 * r["edges"] * s, OUTLINE_DECIMALS)
        stroke = _round((2.0 * area) / outline, STROKE_DECIMALS) if outline else 0.0  # refused below
        auto = "line" if stroke <= line_max else "satin" if stroke <= satin_max else "fill"
        used = auto if r["type"] == "auto" else r["type"]
        if used == "ignore":
            low = high = 0.0
        elif used == "fill":
            # A fill by its area, in cm² (100 mm² each).
            low, high = (_round((area / 100) * d, 0) for d in density["fill"])
        else:
            # A satin column or a line by its length, half its outline, in cm (10 mm each).
            low, high = (_round(((outline / 2) / 10) * d, 0) for d in density[used])
        regions.append({**r, "area_mm2": area, "outline_mm": outline, "stroke_mm": stroke, "auto_type": auto,
                        "used_type": used, "low": low, "high": high})
    # A size so small that a region measures nothing has no stroke width to sort it by (and nothing to sew).
    if s == 0 or any(r["area_mm2"] == 0 or r["outline_mm"] == 0 for r in regions):
        raise PictureError("picture_size_too_small")
    counted = [r for r in regions if r["used_type"] != "ignore"]
    low = sum(r["low"] for r in counted)
    high = sum(r["high"] for r in counted)
    return {
        "scale_mm_per_px": s,
        "width_mm": _round(picture["width_px"] * s, SIZE_DECIMALS),
        "height_mm": _round(picture["height_px"] * s, SIZE_DECIMALS),
        "regions": regions,
        "low": int(low),
        "high": int(high),
        "middle": int(_round((low + high) / 2, 0)),
        "colors": len(counted),
    }


def check_picture(value) -> dict:
    """A picture as the page sends it back with a run or for an estimate: the shape read_picture gives, a typed size
    and each region's type. Raises PictureError("not_a_picture_estimate") on anything else."""
    bad = PictureError("not_a_picture_estimate")
    keys = {"name", "format", "width_px", "height_px", "source_width_px", "source_height_px", "background", "regions",
            "size_side", "size_mm"}
    if not isinstance(value, dict) or set(value) != keys:
        raise bad
    if not isinstance(value["name"], str) or len(value["name"]) > designfile.NAME_MAX or value["format"] not in FORMATS:
        raise bad
    for key in ("width_px", "height_px", "source_width_px", "source_height_px"):
        n = value[key]
        if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= MAX_PIXELS:
            raise bad
    if value["width_px"] > WORK_SIDE or value["height_px"] > WORK_SIDE:
        raise bad
    background = value["background"]
    if not isinstance(background, str) or not (background == "transparent" or _is_hex(background)):
        raise bad
    if value["size_side"] not in SIDES:
        raise PictureError("not_a_choice", choices=list(SIDES))
    size = value["size_mm"]
    if size is None or size == "":
        raise PictureError("picture_size_needed")
    if isinstance(size, bool) or not isinstance(size, (int, float)) or not size == size or size <= 0:
        raise PictureError("picture_size_needed")
    if size > designfile.MAX_MM:
        raise PictureError("picture_size_too_big", maximum=designfile.MAX_MM)
    regions = value["regions"]
    if not isinstance(regions, list) or not 1 <= len(regions) <= MAX_REGIONS:
        raise bad
    total = value["width_px"] * value["height_px"]
    clean = []
    for r in regions:
        if not isinstance(r, dict) or set(r) != {"color", "pixels", "edges", "type"} or not _is_hex(r["color"]):
            raise bad
        for key in ("pixels", "edges"):
            n = r[key]
            if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= 4 * total:
                raise bad
        if r["type"] not in ("auto", *TYPES):
            raise bad
        clean.append({"color": r["color"].lower(), "pixels": r["pixels"], "edges": r["edges"], "type": r["type"]})
    return {**{k: value[k] for k in keys - {"regions", "size_mm", "name", "background"}},
            "name": designfile.clean_name(value["name"]), "background": background.lower(),
            "size_mm": float(size), "regions": clean}


def _is_hex(text) -> bool:
    return isinstance(text, str) and len(text) == 7 and text[0] == "#" and all(
        c in "0123456789abcdefABCDEF" for c in text[1:])
