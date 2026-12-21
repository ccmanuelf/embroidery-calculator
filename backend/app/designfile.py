"""Reading a logo's design file (SPEC.md, *Reading a DST file*).

A Tajima DST file is a 512-byte text header followed by 3-byte records: a stitch, a jump, a color stop or the end.
The records are decoded by pyembroidery's DST reader (MIT, pinned in requirements.in); this module checks that the
bytes are a DST file before handing them over and turns the decoded records into the logo's inputs. It reads the
bytes it is given and writes no file and no database row.

What the file gives: the stitches the machine sews, the colors (blocks of stitches between color stops), the trims
(a run of three or more jumps after a stitch, pyembroidery's default) and the design's
width and height. What it does not give: thread colors or brands. The DST records carry none, only the stops where the
machine changes needle (some tools add thread lines to the header; this module does not read them). A design that
comes back to a color it used before counts that block again.
"""

from __future__ import annotations

import io
import re

from pyembroidery import DstReader, EmbPattern
from pyembroidery.EmbConstant import COLOR_CHANGE, COMMAND_MASK, STITCH, TRIM

# The largest file the app reads, the same as any request body (app.main): about 330,000 records, several times a
# large logo.
MAX_BYTES = 1_000_000
HEADER_BYTES = 512
RECORD_BYTES = 3
# A DST file's own units are tenths of a millimetre.
MM_PER_UNIT = 0.1
NAME_MAX = 120
# A design the app takes: at most 1,000 color blocks and 10 m across, far past any embroidery hoop. The run checks the
# same limits on what the page sends back (app.calc).
MAX_COLORS = 1000
MAX_MM = 10_000


class DesignFileError(ValueError):
    """A file the app cannot read as a DST design. The code names why; the page says it in words."""

    def __init__(self, code: str, **params):
        self.code = code
        self.params = params
        super().__init__(code)


def too_large() -> dict:
    """The refusal of a file over MAX_BYTES, the same from the size check before the route and from the route."""
    return {"error": "file_too_large", "field": "design_file", "params": {"maximum_kb": MAX_BYTES // 1000}}


def clean_name(name: str | None) -> str:
    """The file's name as the person sees it, for the result and its exports: the last part of any path, with no
    control characters, at most 120 characters. In backend/app it is shown and saved as text, and opens no file."""
    base = re.split(r"[\\/]", name or "")[-1]
    base = "".join(ch for ch in base if ch.isprintable()).strip()
    return base[:NAME_MAX]


def _check(data: bytes, name: str) -> None:
    if not data:
        raise DesignFileError("empty_file")
    if len(data) > MAX_BYTES:
        raise DesignFileError("file_too_large", maximum_kb=MAX_BYTES // 1000)
    if name and not name.lower().endswith(".dst"):
        raise DesignFileError("not_dst")
    # Every DST header opens with the design's label field; another kind of file does not.
    if len(data) < HEADER_BYTES + RECORD_BYTES or not data.startswith(b"LA:"):
        raise DesignFileError("not_dst")
    for start in range(HEADER_BYTES, len(data) - RECORD_BYTES + 1, RECORD_BYTES):
        if data[start + 2] & 0b11110011 == 0b11110011:
            return
    raise DesignFileError("no_end")


def read_dst(data: bytes, name: str | None = None) -> dict:
    """The logo's inputs from a DST file's bytes: stitches, colors, trims and size, with the stitches in each color
    block. Raises DesignFileError when the bytes are not a DST design."""
    shown_name = clean_name(name)
    _check(data, shown_name)
    pattern = EmbPattern()
    try:
        DstReader.read(io.BytesIO(data), pattern)
    except Exception:  # a malformed record the reader cannot follow
        raise DesignFileError("not_dst") from None

    blocks: list[int] = [0]
    stitches = trims = 0
    xs: list[float] = []
    ys: list[float] = []
    for x, y, flags in pattern.stitches:
        command = flags & COMMAND_MASK
        if command == STITCH:
            stitches += 1
            blocks[-1] += 1
            xs.append(x)
            ys.append(y)
        elif command == TRIM:
            trims += 1
        elif command == COLOR_CHANGE:
            blocks.append(0)
    if stitches == 0:
        raise DesignFileError("no_stitches")
    # A stop with no stitches after it (one at the very end, or two in a row) changes no color the logo sews.
    per_color = [count for count in blocks if count]
    if len(per_color) > MAX_COLORS:
        raise DesignFileError("too_many_colors", maximum=MAX_COLORS)
    width, height = (max(xs) - min(xs)) * MM_PER_UNIT, (max(ys) - min(ys)) * MM_PER_UNIT
    if max(width, height) > MAX_MM:
        raise DesignFileError("design_too_big", maximum=MAX_MM)
    return {
        "name": shown_name,
        "format": "DST",
        "stitches": stitches,
        "colors": len(per_color),
        "trims": trims,
        "width_mm": round(width, 1),
        "height_mm": round(height, 1),
        "stitches_per_color": per_color,
    }
