"""Exports: copies of a saved result as CSV, XLSX, PDF and the JSON hand-off file.

The CSV, XLSX and PDF carry a cost section only when the result view does,
which it does only for PowerUser and Admin. The hand-off file never carries a
rate or a cost, whoever exports it (conventions note v1.3, section 6).
"""

from __future__ import annotations

import copy
import csv
import io
import json
import math
import re
import string
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from openpyxl import Workbook
from openpyxl.styles import Font

from pathlib import Path

from app import __version__, mathview, report_kit
from app.auth import SOLO_USER
from app.defaults import cost_settings
from app.labels import (CHOICE_WORDS, LIST_WORDS, NOTE_WORDS, REPORT, SECTIONS, SETTINGS, SOURCES, UNIT_WORDS, WORDS, list_name,
                        setting_name, warning_field, warning_text)

CONVENTIONS_VERSION = "1.3"
FORMAT_VERSION = 1
M_PER_YD = 0.9144
M_PER_IN = 0.0254


def shown_parts(total: float, total_expr: str | None, parts: list[tuple[float, str | None]],
                places: int = 2, keep: frozenset[int] = frozenset()) -> list[tuple[float, str | None]]:
    """Parts of a total, shown so they add up to the total as shown: each part is rounded, and the hundredths the
    rounded parts miss go one each to the parts whose rounding moved them furthest the other way (largest remainder).
    A part in `keep` is a figure shown elsewhere on its own (the math view's sewing time), so it keeps its own rounded
    value and takes no hundredth: the math view, the PDF split and the XLSX line read it the same (sweep, Dec 23). The
    figures are not changed, only what is shown. With every expression given, each part also comes as a workbook
    expression that gives the same with ROUND, so a recalculated sheet reads as the typed report."""
    def rnd(x: float) -> float:
        return mathview.rounded(x, places)
    step = 10 ** -places
    shown = [rnd(p) for p, _ in parts]
    missing = round((rnd(total) - sum(shown)) / step)
    free = [k for k in range(len(parts)) if k not in keep]
    order = sorted(free, key=lambda k: (parts[k][0] - shown[k]) * (1 if missing > 0 else -1), reverse=True)
    for n in range(abs(missing)):
        k = order[n % len(order)]
        shown[k] = mathview.rounded(shown[k] + step * (1 if missing > 0 else -1), places)
    exprs: list[str | None] = [None] * len(parts)
    if total_expr is not None and len(parts) == 2 and all(e is not None for _, e in parts):
        (a, ae), (b, be) = parts
        r = lambda e: f"ROUND({e},{places})"  # noqa: E731
        gap = f"ROUND({r(total_expr)}-{r(ae)}-{r(be)},{places})"
        ka, kb = f"(({ae})-{r(ae)})", f"(({be})-{r(be)})"
        if keep == {0}:
            exprs = [r(ae), f"{r(be)}+{gap}"]
        elif keep == {1}:
            exprs = [f"{r(ae)}+{gap}", r(be)]
        else:
            exprs = [f"{r(ae)}+IF({gap}>0,IF({ka}>={kb},{gap},0),IF({gap}<0,IF({ka}<={kb},{gap},0),0))",
                     f"{r(be)}+IF({gap}>0,IF({ka}>={kb},0,{gap}),IF({gap}<0,IF({ka}<={kb},0,{gap}),0))"]
    return list(zip(shown, exprs, strict=True))


# Settings that hold a year: a year never takes a thousands separator ("2027", not "2,027"; sweep, Dec 23).
YEAR_SETTINGS = frozenset({"plan_year"})


def plain(value: float, grouping: bool = True) -> str:
    """A setting's or list's own value as typed: its shortest decimal form, a comma between thousands, no exponent and
    no trailing zeros (20,000; 1,000,000; 2.5), never rounded. A year passes grouping=False: 2027."""
    exact = Decimal(repr(float(value))).normalize()
    text = f"{exact:,f}" if grouping else f"{exact:f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def _shift_num(value: float | None, places: int) -> str:
    """A per-shift figure as shown, or nothing for one a result saved before the shift length existed lacks (its
    sentence then reads "not recorded" without it)."""
    return "" if value is None else _num(value, places)


def _num(value: float, places: int) -> str:
    """Rounded by the one rule every shown number follows (mathview.rounded: half up on the value read to 15
    significant digits), so 15.625 shows as 15.63 on the page, in the math and in every export."""
    exact = Decimal(f"{value:.15g}").quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return f"{exact:,.{places}f}"


class Units:
    def __init__(self, units: str):
        self.metric = units == "metric"

    def length(self, m: float, places: int = 2) -> tuple[str, str]:
        return (_num(m, places), "m") if self.metric else (_num(m / M_PER_YD, places), "yd")

    def short(self, m: float, places: int = 2) -> tuple[str, str]:
        return (_num(m * 100, places), "cm") if self.metric else (_num(m / M_PER_IN, places), "in")

    def area(self, m2: float, places: int = 4) -> tuple[str, str]:
        return (_num(m2, places), "m²") if self.metric else (_num(m2 / M_PER_YD**2, places), "yd²")


def cycle_caption(x: dict, m: dict, key: str) -> str:
    """The cycle chart's caption. A result with the average running speed says the speed its sewing runs at, and
    the set speed it comes from; a result saved before then keeps its set speed (Jan 1)."""
    caption = x[key].format(speed=_num(m["speed_spm"], 0))
    if "running_speed_spm" not in m:
        return caption
    first = x["chart_cycle_caption_first"].format(speed=_num(m["speed_spm"], 0))
    assert caption.startswith(first), key
    return x["chart_cycle_running"].format(speed=_num(m["running_speed_spm"], 0),
                                           pct=_num(m["running_speed_percent"], 0),
                                           set=_num(m["speed_spm"], 0)) + caption[len(first):]


def cones_to_buy(n: dict) -> tuple[int, str]:
    """The needle-thread cones to buy and their math code: per item when colors have their own rows; with none, at
    least one per color (owner, Jan 1). A result saved before then recorded no such figure and bought by length."""
    if "cones_to_buy" in n and not n["counted_per_color"]:
        return n["cones_to_buy"], "cones_min"
    return n["cones_up"], "cones_up"


def table_rows(view: dict, lang: str, units: str) -> list[list[str]]:
    """Section, item, per piece, per order, unit. Numbers rounded only here, for showing."""
    w = WORDS[lang]
    u = Units(units)
    out = view["output"]
    rows: list[list[str]] = []
    n = out["needle"]
    for item in n["items"]:
        label = f'{w["needle"]}: {item["name"]} ({item["color"]}, tex {plain(item["tex"])})'
        pp, unit = u.length(item["per_piece_m"])
        po, _ = u.length(item["per_order_m"], 1)
        rows.append([w["bom"], f'{label}, {w["length"].lower()}', pp, po, unit])
        rows.append([w["bom"], f'{label}, {w["weight"].lower()}', _num(item["per_piece_lb"], 6),
                     _num(item["per_order_lb"], 2), "lb"])
        rows.append([w["bom"], f'{label}, {w["weight"].lower()}', _num(item["per_piece_g"], 3),
                     _num(item["per_order_g"], 1), "g"])
        if n["counted_per_color"]:
            rows.append([w["bom"], f'{label}, {w["cones_exact"].lower()}', "", _num(item["cones_exact"], 2), w["u_cones"]])
            rows.append([w["bom"], f'{label}, {w["cones_up"].lower()}', "", str(item["cones_up"]), w["u_cones"]])
    rows.append([w["bom"], w["cones_exact"], _num(n["cones_per_piece"], 4), _num(n["cones_exact"], 2), w["u_cones"]])
    if "cones_to_buy" in n and not n["counted_per_color"]:
        rows.append([w["bom"], w["cones_length"], "", str(n["cones_up"]), w["u_cones"]])
        rows.append([w["bom"], w["cones_buy_min"], "", str(n["cones_to_buy"]), w["u_cones"]])
    else:
        rows.append([w["bom"], w["cones_up"], "", str(n["cones_up"]), w["u_cones"]])
        if not n["counted_per_color"]:
            rows.append([w["bom"], w["cones_min"], "", str(n["cones_at_least_by_colors"]), w["u_cones"]])

    b = out["bobbin"]
    label = f'{w["bobbin"]} ({b["name"]})'
    pp, unit = u.length(b["per_piece_m"])
    po, _ = u.length(b["per_order_m"])
    rows.append([w["bom"], f'{label}, {w["length"].lower()}', pp, po, unit])
    rows.append([w["bom"], f'{label}, {w["weight"].lower()}', _num(b["per_piece_lb"], 6), _num(b["per_order_lb"], 2), "lb"])
    rows.append([w["bom"], f'{label}, {w["weight"].lower()}', _num(b["per_piece_g"], 3), _num(b["per_order_g"], 1), "g"])
    rows.append([w["bom"], f'{label}, {w["bobbins_exact"].lower()}', _num(b["per_piece_each"], 2),
                 _num(b["per_order_each_exact"], 2), w["each"]])
    rows.append([w["bom"], f'{label}, {w["bobbins_up"].lower()}', "", str(b["per_order_each_up"]), w["each"]])

    for key in ("backing", "topping"):
        s = out.get(key)
        if not s:
            continue
        name = w[key]
        cl, cu = u.short(s["cut_length_m"])
        cw, _ = u.short(s["cut_width_m"])
        rows.append([w["bom"], f'{name}, {w["cut_size"].lower()}', f"{cl} x {cw}", "", cu])
        ca, au = u.area(s["cut_area_m2"])
        rows.append([w["bom"], f'{name}, {w["cut_area"].lower()}', ca, "", au])
        if s["supply"] == "sheet":
            rows.append([w["bom"], f'{name}, {w["sheets_exact"].lower()}', _num(s["pieces_per_garment"], 2),
                         _num(s["sheets_per_order_exact"], 2), w["pieces"]])
            rows.append([w["bom"], f'{name}, {w["sheets_up"].lower()}', "", str(s["sheets_per_order_up"]), w["pieces"]])
        else:
            pp, unit = u.short(s["roll_length_per_piece_m"])
            rows.append([w["bom"], f'{name}, {w["roll_length"].lower()} ({s["across"]} {w["across"]})', pp, "", unit])
            po, unit = u.length(s["roll_length_per_order_m"], 1)
            rows.append([w["bom"], f'{name}, {w["roll_length"].lower()}', "", po, unit])
            rows.append([w["bom"], f'{name}, {w["rolls_exact"].lower()}', "", _num(s["rolls_exact"], 2), w["u_rolls"]])
            rows.append([w["bom"], f'{name}, {w["rolls_up"].lower()}', "", str(s["rolls_up"]), w["u_rolls"]])
            rows.append([w["bom"], f'{name}, {w["offcut"].lower()}', _num(s["offcut_percent"], 1), "", "%"])
        area, au = u.area(s["area_used_per_order_m2"])
        rows.append([w["bom"], f'{name}, {w["area_used"].lower()}', "", area, au])
        if "grams_per_order" in s:
            rows.append([w["bom"], f'{name}, {w["grams"].lower()}', "", _num(s["grams_per_order"], 1), "g"])

    # The capacity rows come first, in the report's order (owner, Dec 20; one order for every table, Dec 23): the rate,
    # the time to finish, the people, then the logo's cycle; the materials follow, as the report's sections do.
    m = out["machine"]
    c = out["capacity"]
    op = out.get("operator")
    rt = out.get("rate")
    crp: list[list[str]] = []
    # A result saved before the shift length existed (Dec 20) recorded none: the shift length and every per-shift
    # figure read "not recorded", with no unit (owner, D6, Dec 23).
    def per_shift(value, places: int, unit: str) -> tuple[str, str]:
        return (w["not_recorded"], "") if value is None else (_num(value, places), unit)

    if rt:
        crp.append([w["crp"], w["rate_head_hour"], "", "", _num(rt["per_head_hour"], 1), w["pieces"]])
        crp.append([w["crp"], w["shift_length"], "", "", *per_shift(rt["shift_hours"], 1, w["hours"])])
        crp.append([w["crp"], w["rate_head_shift"], "", "", *per_shift(rt["per_head_shift"], 1, w["pieces"])])
    if op:
        crp.append([w["crp"], w["pieces_per_operator_hour"], "", "", _num(op["pieces_per_operator_hour"], 1),
                    w["pieces"]])
    if rt and rt["per_operator_hour"] is not None:
        crp.append([w["crp"], w["rate_operator_shift"], "", "", *per_shift(rt["per_operator_shift"], 1, w["pieces"])])
    crp.append([w["crp"], w["pieces_per_hour"], "", "", _num(c["pieces_per_machine_hour"], 1), w["pieces"]])
    if rt:
        crp.append([w["crp"], w["rate_job_shift"], "", "", *per_shift(rt["per_job_shift"], 1, w["pieces"])])
    # The time to finish the order
    crp.append([w["crp"], w["machine_minutes"], _num(m["min_per_piece"], 3), _num(m["min_per_order"], 1), w["minutes"]])
    crp.append([w["crp"], w["machine_hours"], "", _num(m["hours_per_order"], 2), w["hours"]])
    if rt:
        crp.append([w["crp"], w["shifts_for_order"], "", *per_shift(rt["shifts_for_order"], 2, w["shifts"])])
    hours_note = w["legal_max"] if c["hours_source"] == "legal_max" else w["entered"]
    crp.append([w["crp"], f'{w["hours_per_week"]} ({hours_note}, {c["plan_year"]})',
                "", "", _num(c["machine_hours_per_week"], 1), w["hours"]])
    crp.append([w["crp"], w["pieces_per_week"], "", "", _num(c["pieces_per_week"], 1), w["pieces"]])
    due = out.get("due")
    if due:
        crp.append([w["crp"], f'{w["due_date"]}: {due["due_date"]}', "", "", ""])
        crp.append([w["crp"], w["hours_available"], "", _num(due["hours_available"], 2), w["hours"]])
        crp.append([w["crp"], w["hours_spare"], "", _num(due["hours_spare"], 2), w["hours"]])
        crp.append([w["crp"], w["heads_due"], "", str(due["heads_needed"]),
                    w["head"] if due["heads_needed"] == 1 else w["heads"]])
        if due["people_needed"] is not None:
            crp.append([w["crp"], w["people_due"], "", str(due["people_needed"]),
                        w["person"] if due["people_needed"] == 1 else w["people"]])
    # The people and heads the machine needs
    if op:
        limit = w["limit_operator"] if op["limited_by"] == "operator" else w["limit_machine"]
        crp.append([w["crp"], w["people_needed"], "", str(op["people_needed"]), ""])
        crp.append([w["crp"], w["operators_on_machine"], "", _num(op["operators_exact"], 2), ""])
        crp.append([w["crp"], w["heads_per_operator"], "", str(op["heads_per_operator"]), ""])
        crp.append([w["crp"], f'{w["head_min"]} ({w["limited_by"].lower()} {limit})', _num(op["head_min_per_piece"], 3),
                    "", w["minutes"]])
        crp.append([w["crp"], w["head_min_machine"], _num(op["head_min_machine"], 3), "", w["minutes"]])
        crp.append([w["crp"], w["head_min_operator"], _num(op["head_min_operator"], 3), "", w["minutes"]])
        crp.append([w["crp"], w["handling"], _num(op["handling_min"], 2), "", w["minutes"]])
        # A result saved before the wait was worked out (Dec 20) did not record it; it says so, never 0.
        wait = op.get("head_wait_min")
        crp.append([w["crp"], w["head_wait"], w["not_recorded"] if wait is None else _num(wait, 2), "",
                    "" if wait is None else w["minutes"]])
        hooping = w["hooping_machine"] if op["hooping"] == "machine" else w["hooping_frames"]
        crp.append([w["crp"], f'{w["hooping"]}: {hooping}', "", "", ""])
        crp.append([w["crp"], w["pieces_per_operator_week"], "", "", _num(op["pieces_per_operator_week"], 1),
                    w["pieces"]])
        crp.append([w["crp"], w["operator_hours"], "", _num(op["operator_hours_per_order"], 2), w["hours"]])
    # The logo and order: one machine cycle
    crp.append([w["crp"], f'{w["cycle"]} ({m["name"]}, {m["heads"]} {w["head"] if m["heads"] == 1 else w["heads"]})',
                "", "", _num(m["cycle_min"], 2), w["minutes"]])
    rows = crp + rows

    x = out["cross_check"]
    rows.append([w["bobbin_cross_check"], w["bobbin_lasts"], "", _num(x["bobbin_lasts_stitches"], 0), w["stitches"]])
    typed = f' ({w["typed"]})' if x.get("bobbin_change_source") == "typed" else ""
    rows.append([w["bobbin_cross_check"], w["bobbin_change_setting"] + typed, "", _num(x["bobbin_change_every_st"], 0),
                 w["stitches"]])

    if view["shows_costs"] and "cost" in out:
        k = out["cost"]
        rows.append([w["cost"], w["thread_cost"], _num(k["thread_per_piece"], 4), _num(k["thread_per_order_exact"], 2), ""])
        rows.append([w["cost"], w["thread_cost_up"], "", _num(k["thread_per_order_up"], 2), ""])
    # A row is section, item, per piece, per order, per hour/shift/week, unit; a rate or a weekly or shift figure is
    # neither per piece nor per order, so it sits in its own column. Rows written with five cells get that column empty.
    rows = [row if len(row) == 6 else [*row[:4], "", *row[4:]] for row in rows]
    return rows


def _with_operators(view: dict) -> bool:
    return bool(view["output"].get("operator"))


def head_columns(lang: str, view: dict) -> list[str]:
    w = WORDS[lang]
    columns = [w["heads_col"], w["machine_minutes"], w["pieces_per_hour"], w["pieces_per_week"],
               w["hours_for_order"], w["weeks_for_order"]]
    return columns + [w["operators_col"]] if _with_operators(view) else columns


def recorded(value, show, lang: str) -> str:
    """A value a result recorded, as shown, or "not recorded" for one an older result lacks."""
    return WORDS[lang]["not_recorded"] if value is None else show(value)


def no_heads_row(view: dict, lang: str) -> list[str]:
    """The heads table's one row for a result that compared none: "not recorded", the other cells empty."""
    return [WORDS[lang]["not_recorded"]] + [""] * (len(head_columns(lang, view)) - 1)


def heads_recorded(view: dict) -> bool:
    """Whether the result compared heads: one saved before Dec 17 did not."""
    return "head_comparison" in view["output"]


def head_rows(view: dict, lang: str) -> list[list[str]]:
    """Capacity of the same order on 1 head up to the heads the person picked (by default the machine's own, whose row is the one the result above uses)."""
    operators = _with_operators(view)
    return [[str(h["heads"]), _num(h["min_per_piece"], 3), _num(h["pieces_per_machine_hour"], 1),
             _num(h["pieces_per_week"], 1), _num(h["hours_per_order"], 2), _num(h["weeks_for_order"], 2)]
            + ([_num(h["operators"], 2)] if operators else [])
            for h in view["output"].get("head_comparison", [])]


def screen_tables(view: dict, lang: str, units: str) -> dict:
    """What the page shows for a saved result: the same rows the exports write, so the two never differ."""
    w = WORDS[lang]
    return {
        "columns": [w["section"], w["item"], w["per_piece"], w["per_order"], w["per_time"], w["unit"]],
        "rows": table_rows(view, lang, units),
        "settings_columns": [w["setting"], w["value"], w["unit"], w["source"], w["flags"]],
        "settings": settings_rows(view, lang),
        "warnings": warning_rows(view, lang),
        "head_title": w["head_comparison"],
        "heads_note": "" if heads_recorded(view) else w["not_recorded"],
        "head_columns": head_columns(lang, view),
        "heads": head_rows(view, lang),
    }


def settings_rows(view: dict, lang: str) -> list[list[str]]:
    w = WORDS[lang]
    rows = []
    for s in view["settings"]:
        flags = []
        if s["estimated"]:
            note = NOTE_WORDS[lang].get(s["note"], s["note"]) if s["note"] else ""
            flags.append(w["estimated"] + (f" ({note})" if note else ""))
        if s["one_run"]:
            flags.append(w["one_run"])
        value = s["value"]
        yes_no = REPORT[lang]
        shown = "" if value is None else ((yes_no["yes"] if value else yes_no["no"]) if isinstance(value, bool) else plain(value, s["name"] not in YEAR_SETTINGS)
                                          if isinstance(value, (int, float)) else CHOICE_WORDS[lang].get(value, str(value)))
        source = SOURCES[lang].get(s["source"], s["source"])
        if s["name"] == "machine_hours_per_week" and value is None:
            # Left empty, the setting takes the legal weekly maximum for the plan year: show the hours this run used.
            c = view["output"]["capacity"]
            shown = plain(c["machine_hours_per_week"])
            source = f'{w["legal_max"]} ({c["plan_year"]})'
        rows.append([setting_name(lang, s["name"]), shown, UNIT_WORDS[lang].get(s["unit"], s["unit"]), source,
                     "; ".join(flags)])
    # Waste and cone length live on each thread item, so the items this result used are listed with them.
    for item in view["output"]["needle"]["items"]:
        name = f'{item["name"]} ({item["color"]})'
        rows.append([f'{name}: {w["waste"]}', plain(item["waste_percent"]), "%", SOURCES[lang]["default"], ""])
        rows.append([f'{name}: {w["cone"]}', plain(item["cone_length_m"]), "m", SOURCES[lang]["default"], ""])
    return rows


def warning_rows(view: dict, lang: str) -> list[list[str]]:
    """Each warning as the field it is about, in words, and its message."""
    items = {row["id"]: row["name"] for row in (view.get("lists") or {}).get("thread_items", [])}
    items.update({i["thread_item_id"]: i["name"] for i in view["output"]["needle"]["items"]})
    return [[warning_field(lang, x["row"], items), warning_text(lang, x)] for x in view["output"]["warnings"]]


FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _cell(value):
    """A spreadsheet reads text that starts with = + - @ as a formula; a leading quote keeps it text.

    Result names, user names, list names and notes are typed by people, so every text cell goes through here.
    """
    if isinstance(value, str) and value.startswith(FORMULA_START):
        return "'" + value
    return value


def _safe(row: list) -> list:
    return [_cell(v) for v in row]


def design_size(file: dict, units: str) -> str:
    """The design's width x height: millimetres with the metric switch on, as the page shows it; otherwise inches."""
    if Units(units).metric:
        return f'{_num(file["width_mm"], 1)} x {_num(file["height_mm"], 1)} mm'
    return f'{_num(file["width_mm"] / 1000 / M_PER_IN, 2)} x {_num(file["height_mm"] / 1000 / M_PER_IN, 2)} in'


def design_file_line(view: dict, units: str) -> str | None:
    """The design file's name and size, as one line, when the logo's numbers came from one."""
    file = view["output"]["inputs_used"].get("design_file")
    if not file:
        return None
    return f'{file["name"] or "DST"} · {design_size(file, units)}'


def from_file_line(view: dict, lang: str) -> str:
    """The inputs that still hold the design file's numbers, by name and value."""
    used = view["output"]["inputs_used"]
    return ", ".join(f'{INPUT_LABELS[lang][n]} {_num(used[n], 0)}' for n in view["output"].get("from_file", []))


def typed_over_line(view: dict, lang: str) -> str:
    """The inputs typed over the design file's numbers: the value used, then the file's own number."""
    used = view["output"]["inputs_used"]
    file = used.get("design_file") or {}
    word = WORDS[lang]["file_value"]
    return ", ".join(f'{INPUT_LABELS[lang][n]} {_num(used[n], 0)} ({word} {_num(file[n], 0)})'
                     for n in view["output"].get("typed_over_file", []))


def picture_line(view: dict, units: str) -> str | None:
    """The logo picture's name and the size it was estimated at, as one line, when the logo came from a picture."""
    pic, est = view["output"]["inputs_used"].get("picture"), view["output"].get("picture")
    if not pic or not est:
        return None
    return f'{pic["name"] or pic["format"]} · {design_size(est, units)}'


def picture_range_line(view: dict, lang: str) -> str:
    """The picture's stitch range, its middle and the colors it counts."""
    est = view["output"]["picture"]
    return WORDS[lang]["picture_range"].format(low=_num(est["low"], 0), high=_num(est["high"], 0),
                                               middle=_num(est["middle"], 0), colors=est["colors"])


def from_picture_line(view: dict, lang: str) -> str:
    """The inputs that still hold the picture's estimate, by name and value."""
    used = view["output"]["inputs_used"]
    return ", ".join(f'{INPUT_LABELS[lang][n]} {_num(used[n], 0)}' for n in view["output"].get("from_picture", []))


def picture_guess(view: dict, name: str) -> float:
    """The picture's own number for a logo input: the middle of the range for stitches, the regions for colors."""
    est = view["output"]["picture"]
    return est["middle"] if name == "stitches" else est["colors"]


def typed_over_picture_line(view: dict, lang: str) -> str:
    """The inputs typed over the picture's estimate: the value used, then the estimate's own number."""
    used = view["output"]["inputs_used"]
    word = WORDS[lang]["estimate_value"]
    return ", ".join(f'{INPUT_LABELS[lang][n]} {_num(used[n], 0)} ({word} {_num(picture_guess(view, n), 0)})'
                     for n in view["output"].get("typed_over_picture", []))


def picture_region_rows(view: dict, lang: str) -> list[list[str]]:
    """One row per region of the picture: its color, the type it was counted as and its low to high stitches."""
    w = WORDS[lang]
    rows = []
    for k, r in enumerate(view["output"]["picture"]["regions"], start=1):
        kind = mathview.region_kind(lang, r["used_type"], r.get("share"))
        if r["used_type"] != r["auto_type"]:
            kind += f' ({w["chosen"]})'
        rows.append([w["picture_region"].format(n=k, color=r["color"]),
                     kind if r["used_type"] == "ignore" else
                     f'{kind} · {_num(r["low"], 0)} {w["to"]} {_num(r["high"], 0)}'])
    return rows


# The name a result takes when it is saved unnamed (api.py), in either language: it reads in the report's language.
def in_language(view: dict, lang: str) -> dict:
    """The view with the shipped names on its lists (thread items, machines, hoops, bobbins, a thread's type) in the
    reader's language, for the page and the CSV, XLSX and PDF. The hand-off file keeps the stored names."""
    if not LIST_WORDS[lang]:
        return view
    view = copy.deepcopy(view)
    out = view["output"]
    for item in out["needle"]["items"]:
        item["name"] = list_name(item["name"], lang)
    for key in ("bobbin", "machine"):
        out[key]["name"] = list_name(out[key]["name"], lang)
    for rows in (view.get("lists") or {}).values():
        for row in rows:
            for field in ("name", "type", "color"):
                if field in row:
                    row[field] = list_name(row[field], lang)
    for w in out.get("warnings", []):
        if "item" in w.get("params", {}):
            w["params"]["item"] = list_name(w["params"]["item"], lang)
    return view


def local_time(stamp: str) -> str:
    """A stored time (ISO 8601 with its UTC offset) in this computer's own time zone, the one the app runs in, with
    that zone's offset written beside it, so a reader elsewhere can tell it apart: "2026-12-22 10:05 UTC-06:00"."""
    when = datetime.fromisoformat(stamp)
    if when.tzinfo is None:  # stored in UTC by every version (app.db.now)
        when = when.replace(tzinfo=UTC)
    local = when.astimezone()
    offset = local.strftime("%z")
    return f'{local:%Y-%m-%d %H:%M} UTC{offset[:3]}:{offset[3:]}'


def run_by(view: dict, lang: str) -> str:
    """Who ran a result: the account's name, or in solo mode this computer (the public demo, on the demo), in the
    reader's language."""
    if view["run_by"] != SOLO_USER:
        return view["run_by"]
    return WORDS[lang]["demo_by" if view.get("on_demo") else "solo_by"]


def stored_name(result_id: int, name: str) -> str:
    """A result's name as typed, or "" for a result saved unnamed. Since Dec 23 an unnamed result stores ""; one saved
    unnamed before then stores "Order <its own number>", which reads as unnamed too. A typed name stays as typed."""
    return "" if result_id is not None and name == f"Order {result_id}" else name


def shown_name(name: str, lang: str, result_id: int) -> str:
    """The result's name as it reads in this language: an unnamed result reads "Order 10" or "Orden 10"; a name
    someone typed stays as typed."""
    return name if name or result_id is None else WORDS[lang]["default_name"].format(n=result_id)


def about(view: dict) -> tuple[str, str]:
    """The product or style and the description the order names, as typed; a result saved before the fields existed
    names none."""
    inputs = view.get("inputs") or {}
    return (inputs.get("product") or "").strip(), (inputs.get("description") or "").strip()


def subject_line(view: dict, lang: str) -> str:
    """What the numbers are for: "Product: <product> · <description>", or a plain note that the order names none."""
    w = WORDS[lang]
    named = " · ".join(part for part in about(view) if part)
    return w["product_line"].format(product=named) if named else w["no_product"]


def _header(view: dict, lang: str, units: str = "us") -> list[list[str]]:
    w = WORDS[lang]
    product, description = about(view)
    rows = [[w["result"], view["name"]],
            [w["product"], product or ("" if description else w["not_named"])], [w["description"], description],
            [w["run_by"], run_by(view, lang)], [w["run_at"], local_time(view["run_at"])],
            [w["settings_version"], str(view["settings_version"])]]
    line = design_file_line(view, units)
    if line:
        rows += [[w["design_file"], line], [w["from_file_inputs"], from_file_line(view, lang) or w["none"]]]
        typed = typed_over_line(view, lang)
        if typed:
            rows.append([w["typed_over_inputs"], typed])
    line = picture_line(view, units)
    if line:
        rows += [[w["picture"], line], [w["picture_estimate"], picture_range_line(view, lang)],
                 [w["from_picture_inputs"], from_picture_line(view, lang) or w["none"]]]
        typed = typed_over_picture_line(view, lang)
        if typed:
            rows.append([w["typed_over_picture_inputs"], typed])
        rows += picture_region_rows(view, lang)
    return rows


def to_csv(view: dict, lang: str, units: str) -> bytes:
    w = WORDS[lang]
    buf = io.StringIO()
    out = csv.writer(buf)
    for row in _header(view, lang, units):
        out.writerow(_safe(row))
    out.writerow([])
    out.writerow([w["section"], w["item"], w["per_piece"], w["per_order"], w["per_time"], w["unit"]])
    out.writerows(map(_safe, table_rows(view, lang, units)))
    out.writerow([])
    out.writerow([w["head_comparison"]])
    out.writerow(head_columns(lang, view))
    out.writerows(head_rows(view, lang) or [no_heads_row(view, lang)])
    out.writerow([])
    out.writerow([w["settings"], w["value"], w["unit"], w["source"], w["flags"]])
    out.writerows(map(_safe, settings_rows(view, lang)))
    out.writerow([])
    out.writerow([w["warnings"], w["message"]])
    out.writerows(map(_safe, warning_rows(view, lang) or [[w["none"], ""]]))
    return buf.getvalue().encode("utf-8-sig")


# ---------------------------------------------------------------- the report (XLSX and PDF)

INPUT_LABELS = {
    "en": {"stitches": "Stitch count per logo", "colors": "Colors", "quantity": "Order quantity (pieces)",
           "trims": "Trims", "logos": "Logos per piece", "pieces_per_hoop": "Pieces per hoop", "layers": "Backing layers",
           "hoop_id": "Hoop", "topping": "Topping", "thread_item_id": "Needle thread item", "machine_id": "Machine",
           "bobbin_id": "Bobbin", "compare_heads": "Heads compared, up to",
           "bobbin_stitches": "Stitches one bobbin lasts (typed)", "heads_per_operator": "Heads per operator",
           "due_date": "Due date"},
    "es": {"stitches": "Puntadas por logo", "colors": "Colores", "quantity": "Cantidad de la orden (piezas)",
           "trims": "Cortes de hilo", "logos": "Logos por pieza", "pieces_per_hoop": "Piezas por bastidor",
           "layers": "Capas de entretela", "hoop_id": "Bastidor", "topping": "Cubridor",
           "thread_item_id": "Hilo de aguja", "machine_id": "Máquina", "bobbin_id": "Bobina",
           "compare_heads": "Cabezas comparadas, hasta",
           "bobbin_stitches": "Puntadas que dura una bobina (escritas)",
           "heads_per_operator": "Cabezas por operador", "due_date": "Fecha de entrega"},
}
LIST_OF = {"hoop_id": "hoops", "thread_item_id": "thread_items", "machine_id": "machines", "bobbin_id": "bobbins"}

# The visual standard's light theme (frontend/src/design-system/tokens.css), the only colors the report uses.
INK, MUTED, SUBTLE = "151A24", "3F4655", "4F5767"
ANSWER, BORDER, BAND, PRIMARY, WARN_SOFT, WARN_LINE = "EEF2F8", "E2E4E8", "F4F5F2", "1F47C8", "FFF0E0", "F0A65C"


def _rgb(hex_: str) -> tuple[int, int, int]:
    return int(hex_[0:2], 16), int(hex_[2:4], 16), int(hex_[4:6], 16)


def report(view: dict, lang: str, units: str) -> dict:
    """What the PDF and the XLSX show, in the order the page shows it: the answer, what to buy, the inputs that took a
    default, the math, then the tables."""
    r = REPORT[lang]
    out = view["output"]
    u = Units(units)
    m, c = out["machine"], out["capacity"]
    head_word = WORDS[lang]["head"] if m["heads"] == 1 else WORDS[lang]["heads"]
    answer = {
        "label": r["answer_label"], "value": _num(c["pieces_per_week"], 1), "unit": r["answer_unit"],
        "second": r["answer_second"].format(quantity=_num(out["inputs_used"]["quantity"], 0),
                                            weeks=_num(c["weeks_for_order"], 2), hours=_num(m["hours_per_order"], 2)),
        "week": r["answer_week"].format(hours=_num(c["machine_hours_per_week"], 1), machine=m["name"],
                                        heads=m["heads"], head_word=head_word),
    }
    op = out.get("operator")
    if op:
        x_ = SECTIONS[lang]
        answer["people"] = x_["people_line"].format(
            people=op["people_needed"], operators=_num(op["operators_exact"], 2), per_operator=op["heads_per_operator"])
        answer["limit"] = x_["limit_line"].format(
            limit=x_["limit_operator"] if op["limited_by"] == "operator" else x_["limit_machine"],
            per_operator_week=_num(op["pieces_per_operator_week"], 1))
        answer["hooping"] = x_["hooping_machine_line"] if op["hooping"] == "machine" else x_["hooping_frames_line"]
    n, b = out["needle"], out["bobbin"]
    buy, buy_code = cones_to_buy(n)
    length, lu = u.length(n["per_order_m"], 1)
    # The same details as XLSX formulas: a length in yards is the metres cell over metres per yard.
    in_units = (lambda code: code) if u.metric else (lambda code: f"{code}/{M_PER_YD!r}")
    live = report_kit.live
    materials = [
        {"label": r["cones"], "code": buy_code, "exact_code": "cones_exact", "to_buy": buy,
         "exact": _num(n["cones_exact"], 2), "detail": f'{_num(n["per_order_lb"], 2)} lb · {length} {lu}',
         "live": live("{lb} lb · {length} " + lu, lb=("needle_lb_order", 2),
                      length=(in_units("needle_m_order"), 1))},
        {"label": r["bobbins"], "code": "bobbins_up", "exact_code": "bobbins_exact", "to_buy": b["per_order_each_up"],
         "exact": _num(b["per_order_each_exact"], 2), "detail": f'{_num(b["per_order_lb"], 2)} lb',
         "live": live("{lb} lb", lb=("bobbin_lb_order", 2))},
    ]
    for key in ("backing", "topping"):
        s = out.get(key)
        if not s:
            continue
        cs = "_t" if key == "topping" else ""
        if s["supply"] == "sheet":
            materials.append({"label": r[f"{key}_sheets"], "code": "sheets_up" + cs, "exact_code": "sheets_exact" + cs,
                              "to_buy": s["sheets_per_order_up"], "exact": _num(s["sheets_per_order_exact"], 2), "detail": ""})
        else:
            rl, ru = u.length(s["roll_length_per_order_m"], 1)
            materials.append({"label": r[f"{key}_rolls"], "code": "rolls_up" + cs, "exact_code": "rolls_exact" + cs,
                              "to_buy": s["rolls_up"], "exact": _num(s["rolls_exact"], 2), "detail": f"{rl} {ru}",
                              "live": live("{v} " + ru, v=(in_units("roll_m_order" + cs), 1))})
    if view["shows_costs"] and "cost" in out:
        materials.append({"label": r["thread_cost"], "code": "cost_order_up", "exact_code": "cost_order",
                          "to_buy": _num(out["cost"]["thread_per_order_up"], 2),
                          "exact": _num(out["cost"]["thread_per_order_exact"], 2), "detail": ""})
    defaults = []
    used = out["inputs_used"]
    lists = view.get("lists") or {}
    for name in out.get("defaults_used", []):
        value = used.get(name)
        if name in LIST_OF:
            value = next((row["name"] for row in lists.get(LIST_OF[name], []) if row["id"] == value), value)
        if name == "topping":
            value = r["yes"] if value else r["no"]
        defaults.append([INPUT_LABELS[lang][name], str(value)])
    return {"words": r, "answer": answer, "materials": materials, "defaults": defaults,
            "math": mathview.build(view, lang, units)}


def _source(q: "mathview.Q", view: dict, lang: str) -> str:
    r = REPORT[lang]
    kind, _, name = q.src.partition(":")
    if kind == "input":
        if name in view["output"].get("defaults_used", []):
            return r["src_default"]
        if name in view["output"].get("from_file", []):
            return r["src_file"]
        if name in view["output"].get("typed_over_file", []):
            # The file's own number beside the typed one, as the PDF, the CSV and the hand-off file give it.
            file = view["output"]["inputs_used"]["design_file"]
            return r["src_typed_over"].format(n=_num(file[name], 0))
        if name in view["output"].get("from_picture", []):
            return r["src_picture"]
        if name in view["output"].get("typed_over_picture", []):
            return r["src_typed_over_picture"].format(n=_num(picture_guess(view, name), 0))
        return r["src_typed"]
    if kind == "picture":
        return r["src_picture_measured"]
    if kind == "picture_size":
        return r["src_typed"]
    if kind == "setting":
        row = next((s for s in view["settings"] if s["name"] == name), None)
        if row is None:
            return ""
        tag = SOURCES[lang].get(row["source"], row["source"])
        return tag + (f' · {WORDS[lang]["estimated"]}' if row["estimated"] else "")
    return r["src_list"] if kind == "list" else ""


def to_xlsx(view: dict, lang: str, units: str) -> bytes:
    """The report as a workbook, in the PDF's order: a summary with one line per answer and a link to its sheet, a
    sheet per section (question, conditions, answer, chart, then its math as live formulas on named cells), the
    inputs and settings those formulas start from, then the full tables. The math comes from the same tree the page
    shows, so the workbook and the page agree; change an input on the Inputs sheet and every section recalculates."""
    from openpyxl.chart import BarChart, Reference
    from openpyxl.worksheet.hyperlink import Hyperlink
    from openpyxl.styles import Alignment, Border, PatternFill, Side
    from openpyxl.workbook.defined_name import DefinedName

    w, rep = WORDS[lang], report(view, lang, units)
    r, x = rep["words"], SECTIONS[lang]
    layout = pdf_report(view, lang, units)
    K = report_kit
    wb = Workbook()
    sans, display, mono = "Source Sans 3", "Archivo", "Consolas"
    band = PatternFill("solid", fgColor=K.BAND)
    answer_fill = PatternFill("solid", fgColor=K.ANSWER)
    warn_fill = PatternFill("solid", fgColor=K.WARN_SOFT)
    line = Side(style="thin", color=K.BORDER)
    boxed = Border(top=line, bottom=line, left=line, right=line)
    head = Font(name=sans, bold=True, color=K.INK, size=11)
    body = Font(name=sans, color=K.INK, size=11)
    strong = Font(name=sans, bold=True, color=K.INK, size=11)
    muted = Font(name=sans, color=K.MUTED, size=10)
    heading = Font(name=display, bold=True, color=K.INK, size=13)
    title_font = Font(name=display, bold=True, color=K.INK, size=18)
    code_font = Font(name=mono, color=K.SUBTLE, size=10)
    wrap = Alignment(wrap_text=True, vertical="top")
    widths = {"A": 6, "B": 44, "C": 22, "D": 16, "E": 14, "F": 66, "G": 58}

    def header_row(ws, row: int, values: list, start: int = 1):
        for k, v in enumerate(values, start=start):
            cell = ws.cell(row, k, v)
            cell.font, cell.fill, cell.border = head, band, boxed

    names: dict[str, str] = {}

    def define(code: str, ws, row: int):
        names[code] = code
        wb.defined_names[code] = DefinedName(code, attr_text=f"'{ws.title}'!$D${row}")

    # The words each live text formula stands for, kept to store beside it as its last calculated value.
    statics: dict[tuple[str, str], str] = {}

    def text_cell(ws, row: int, col: int, live, static: str):
        formula = K.live_formula(live, known)
        cell = ws.cell(row, col, formula or _cell(static))
        if formula and re.search(r'&|"|FIXED\(', formula):  # text; a bare number is calculated below
            statics[(ws.title, cell.coordinate)] = static
        return cell

    summary = wb.active
    summary.title = r["summary"][:31]
    sheets = {s.key: wb.create_sheet(s.title[:31]) for s in layout.sections}
    math_ws = wb.create_sheet(r["math_sheet"][:31])
    inputs = wb.create_sheet(x["inputs_sheet"][:31])

    # Inputs and settings: the named cells every formula starts from.
    math = rep["math"]
    inputs.cell(1, 1, x["inputs_sheet"]).font = title_font
    inputs.cell(2, 1, x["inputs_lead"]).font = muted
    header_row(inputs, 4, [r["step"], r["name"], r["code"], w["value"], w["unit"], r["from"]])
    row = 5
    for code, q in math.inputs.items():
        inputs.cell(row, 2, q.label).font = body
        inputs.cell(row, 3, code).font = code_font
        inputs.cell(row, 4, q.value).font = strong
        inputs.cell(row, 6, _source(q, view, lang)).font = muted
        define(code, inputs, row)
        row += 1
    for col, width in widths.items():
        inputs.column_dimensions[col].width = width

    # Every formula gets a name before any sheet is written, since a section can use a result from a later sheet.
    names.update({code: code for code in math_codes(math)})
    known = set(names)  # the cells a sentence's formula may read

    # One sheet per section, in the PDF's order.
    answer_code = {"rate": "head_pieces_hour", "time": "hours_order",
                   "people": "people_needed" if view["output"].get("operator") else "heads",
                   "cycle": "cycle_min", "materials": cones_to_buy(view["output"]["needle"])[1], "cost": "cost_order_up"}
    total = len(layout.sections)
    rows_at: dict[str, int] = {}
    for n, section in enumerate(layout.sections, start=1):
        ws = sheets[section.key]
        for col, width in widths.items():
            ws.column_dimensions[col].width = width
        named = f'{view["name"]} · {layout.product}' if layout.product else view["name"]
        ws.cell(1, 1, _cell(f'{x["section_of"].format(n=n, total=total)} · {r["app"]} · {named}')).font = muted
        ws.cell(2, 1, section.title).font = title_font
        q = ws.cell(3, 1, _cell(section.question))
        q.font, q.alignment = Font(name=sans, size=12, color=K.INK), wrap
        ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=6)
        ws.row_dimensions[3].height = 32
        row = 5
        ws.cell(row, 1, x["conditions"]).font = heading
        row += 1
        header_row(ws, row, [x["condition"], w["value"], "", x["marks"]], start=2)
        for cond in section.conditions:
            row += 1
            ws.cell(row, 2, cond.label).font = body
            text_cell(ws, row, 3, cond.live, cond.value).font = strong
            tag = ws.cell(row, 5, ", ".join(cond.tags))
            tag.font = Font(name=sans, size=10, color=K.WARN if cond.warn else K.MUTED)
            if cond.warn:
                tag.fill = warn_fill
        row += 2
        ws.cell(row, 1, x["answer"]).font = heading
        row += 1
        rows_at[section.key] = row
        if section.answer:
            a = section.answer
            for cc in range(2, 7):
                for rr in range(row, row + 2 + len(a.lines)):
                    ws.cell(rr, cc).fill = answer_fill
            ws.cell(row, 2, a.label).font = Font(name=sans, bold=True, size=11, color=K.MUTED)
            big = ws.cell(row + 1, 2, f"={answer_code[section.key]}")
            big.font = Font(name=display, bold=True, size=24, color=K.INK)
            big.number_format = NUMBER_FORMAT[section.key]
            big.alignment = Alignment(horizontal="left", vertical="center")
            ws.cell(row + 1, 3, a.unit).font = Font(name=display, bold=True, size=12, color=K.MUTED)
            ws.row_dimensions[row + 1].height = 30
            for k, text in enumerate(a.lines):
                live_ = a.live_lines[k] if k < len(a.live_lines) else None
                text_cell(ws, row + 2 + k, 2, live_, text).font = Font(
                    name=sans, bold=k == 0, size=10.5, color=K.MUTED)
            row += 3 + len(a.lines)
        if section.key == "materials":
            header_row(ws, row, ["", r["to_buy"], r["exact"], r["detail"]], start=2)
            for mat in rep["materials"]:
                if mat["code"].startswith("cost"):
                    continue
                row += 1
                ws.cell(row, 2, mat["label"]).font = body
                ws.cell(row, 3, f'={mat["code"]}' if mat["code"] in math_codes(math) else mat["to_buy"]).font = strong
                ws.cell(row, 4, f'={mat["exact_code"]}' if mat["exact_code"] in math_codes(math) else mat["exact"]).font = body
                text_cell(ws, row, 5, mat.get("live"), mat["detail"]).font = muted
            row += 2
        # The chart, drawn by the spreadsheet program from cells on this sheet.
        chart = None
        if section.key == "rate" and "head_pieces_shift" in known:
            # Pieces a shift at the three levels, read from the Math sheet's cells; a result that recorded no shift
            # length has none, and no chart (D6).
            levels = [(x["level_head"], "=head_pieces_shift")]
            if "op_pieces_shift" in known:
                levels.append((x["level_operator"], "=op_pieces_shift"))
            levels.append((x["level_job"], "=job_pieces_shift"))
            ws.cell(row, 1, x["chart_rate"]).font = heading
            row += 1
            header_row(ws, row, ["", "", x["rate_axis"]], start=2)
            first = row + 1
            for label, formula in levels:
                row += 1
                ws.cell(row, 2, label).font = body
                cell = ws.cell(row, 4, formula)
                cell.font, cell.number_format = strong, "#,##0.0"
            chart = BarChart()
            chart.add_data(Reference(ws, min_col=4, min_row=first - 1, max_row=row), titles_from_data=True)
            chart.set_categories(Reference(ws, min_col=2, min_row=first, max_row=row))
            chart.title, chart.y_axis.title = x["chart_rate"], x["rate_axis"]
        elif section.key == "people":
            ws.cell(row, 1, x["chart_heads"]).font = heading
            row += 1
            header_row(ws, row, [x["heads_axis"], "", x["pieces_axis"]], start=2)
            first = row + 1
            for item in view["output"].get("head_comparison") or []:
                row += 1
                ws.cell(row, 2, item["heads"]).font = body
                # The same steps as the math (minutes per piece, pieces an hour, pieces a week), at full precision;
                # the cell shows one decimal, as the math does.
                if "head_min" in known:
                    # The operator model: every head keeps the same pace, so the row divides it by its heads.
                    formula = f"=60/((head_min)/(B{row}))*hours_week" \
                        if "hours_week" in known else item["pieces_per_week"]
                else:
                    formula = (f"=60/((cycle_min*logos)/(B{row}*per_hoop))*hours_week"
                               if {"cycle_min", "logos", "per_hoop", "hours_week"} <= known
                               else item["pieces_per_week"])
                cell = ws.cell(row, 4, formula)
                cell.font, cell.number_format = body, "#,##0.0"
            chart = BarChart()
            chart.add_data(Reference(ws, min_col=4, min_row=first - 1, max_row=row), titles_from_data=True)
            chart.set_categories(Reference(ws, min_col=2, min_row=first, max_row=row))
            chart.title, chart.x_axis.title, chart.y_axis.title = x["chart_heads"], x["heads_axis"], x["pieces_axis"]
        elif section.key in ("cycle", "cost") or (section.key == "time" and "hours_spare" in known):
            if section.key == "cycle":
                title, parts = x["chart_cycle"], [(x["sewing"], "=sew_min"), (x["stops"], "=cycle_min-sew_min")]
            elif section.key == "time":
                # The order against the hours to the due date: what it uses, then what is left or what it lacks.
                # Each label follows the result, as the PDF's: when the order fits, the first bar is what it needs and
                # the second what is left; when it is short, the first is the hours to the due date and the second
                # the shortfall. The label cells recalculate with the numbers.
                title = x["chart_due"]
                fits = view["output"]["due"]["fits"]

                def pick(yes: str, no: str) -> tuple[str, str]:
                    formula = f'=IF(hours_spare>=0,"{yes.replace(chr(34), chr(34) * 2)}","{no.replace(chr(34), chr(34) * 2)}")'
                    return formula, yes if fits else no
                parts = [(pick(x["order_needs"], x["hours_to_due_plain"]), "=MIN(hours_order,hours_available)"),
                         (pick(x["to_spare"], x["short"]), "=ABS(hours_spare)")]
            else:
                title = x["chart_cost"]
                parts = [(x["thread_used"], "=cost_order"), (x["left_on_cones"], "=cost_order_up-cost_order")]
            ws.cell(row, 1, title).font = heading
            row += 1
            header_row(ws, row, ["", "", w["value"]], start=2)
            first = row + 1
            label_cells = []
            for label, formula in parts:
                row += 1
                if isinstance(label, tuple):  # a live label: its formula, and the words it shows now
                    cell = ws.cell(row, 2, label[0])
                    statics[(ws.title, cell.coordinate)] = label[1]
                else:
                    cell = ws.cell(row, 2, label)
                cell.font = body
                label_cells.append(cell.coordinate)
                cell = ws.cell(row, 4, formula)
                cell.font, cell.number_format = strong, "#,##0.00"
            chart = BarChart()
            chart.type, chart.grouping, chart.overlap = "bar", "stacked", 100
            for k in range(first, row + 1):
                series_ref = Reference(ws, min_col=4, min_row=k, max_row=k)
                chart.add_data(series_ref, titles_from_data=False)
                chart.series[-1].tx = None
            from openpyxl.chart.series import SeriesLabel
            from openpyxl.chart.data_source import StrRef
            for k, s_ in enumerate(chart.series):
                label = parts[k][0]
                if isinstance(label, tuple):
                    col_, row_ = re.match(r"([A-Z]+)(\d+)", label_cells[k]).groups()
                    s_.tx = SeriesLabel(strRef=StrRef(f"'{ws.title}'!${col_}${row_}"))
                else:
                    s_.tx = SeriesLabel(v=label)
            chart.title = title
        if chart is not None:
            row = max(row, rows_at[section.key] + 17)  # the chart sits beside the answer; the math starts below it
            colors = [K.CHART_1, K.CHART_2]
            for k, s_ in enumerate(chart.series):
                s_.graphicalProperties.solidFill = colors[k % 2]
                s_.graphicalProperties.line.solidFill = colors[k % 2]
            chart.legend = None if section.key in ("people", "rate") else chart.legend
            chart.height, chart.width = 7.5, 16
            ws.add_chart(chart, f"F{rows_at[section.key]}")
            row += 2

        # The math behind it lives on the Math sheet, after the sections (owner, Dec 20).

    # The math behind every number: the same formulas as the PDF, live, on one sheet after the sections.
    ws = math_ws
    for col, width in widths.items():
        ws.column_dimensions[col].width = width
    ws.cell(1, 1, f'{r["app"]} · {view["name"]}').font = muted
    ws.cell(2, 1, x["math_all"]).font = title_font
    ws.cell(3, 1, r["math_xlsx_lead"]).font = muted
    row = 4
    for i, step in enumerate(math.steps, start=1):
        row += 1
        ws.cell(row, 1, step["title"]).font = Font(name=display, bold=True, size=11.5, color=K.INK)
        if step["note"]:
            row += 1
            ws.cell(row, 1, step["note"]).font = muted
        row += 1
        header_row(ws, row, [r["step"], r["name"], r["code"], w["value"], w["unit"], r["formula"], r["numbers"]])
        row += 1
        for f in step["formulas"]:
            parts_ = f.parts(lang)
            ws.cell(row, 1, i).font = muted
            ws.cell(row, 2, f.label).font = body
            ws.cell(row, 3, f.code).font = code_font
            expr = mathview.excel(f.term, names)
            # Full precision, shown at the screen's decimals: a recalculated sheet ends on the answer's numbers. The
            # picture's estimate rounds every step by its own rule (app.picture), so its formulas keep that rounding.
            rounds = step["key"] == "picture" and f.decimals is not None
            value = ws.cell(row, 4, f"=ROUND({expr},{f.decimals})" if rounds else f"={expr}")
            value.font = strong
            if f.decimals is not None:
                value.number_format = "0" if f.decimals == 0 else "0." + "0" * f.decimals
            ws.cell(row, 5, f.unit).font = muted
            ws.cell(row, 6, mathview.as_text(parts_["formula"])).font = body
            numbers = ws.cell(row, 7, mathview.as_text(parts_["values"]))
            numbers.data_type = "s"  # it starts with "=", and it is text to read, not a formula
            numbers.font = muted
            for col in (6, 7):
                ws.cell(row, col).alignment = wrap
            define(f.code, ws, row)
            row += 1

    # Summary: one line per answer, each linking to its sheet, then the defaults it used.
    ws = summary
    ws.cell(1, 1, r["app"]).font = Font(name=display, bold=True, size=20, color=K.INK)
    ws.cell(2, 1, _cell(view["name"])).font = Font(name=display, bold=True, size=14, color=K.INK)
    ws.cell(3, 1, _cell(layout.meta)).font = muted
    ws.cell(4, 1, _cell(layout.subject)).font = Font(name=sans, bold=True, size=12, color=K.INK)
    ws.cell(5, 1, x["answers"]).font = heading
    header_row(ws, 6, [x["answer"], w["value"], w["unit"], r["detail"], x["go_to_sheet"]])
    keys = [s.key for s in layout.sections]
    row = 6
    for cover in layout.cover:
        row += 1
        for cc in range(1, 6):
            ws.cell(row, cc).fill = answer_fill
        ws.cell(row, 1, cover.label).font = Font(name=sans, bold=True, size=11, color=K.MUTED)
        value = ws.cell(row, 2, f"={answer_code[cover.section]}")
        value.font = Font(name=display, bold=True, size=16, color=K.INK)
        value.number_format = NUMBER_FORMAT[cover.section]
        ws.cell(row, 3, cover.unit).font = muted
        text_cell(ws, row, 4, cover.live_detail, cover.detail).font = muted
        target = sheets[cover.section]
        link = ws.cell(row, 5, x["section_n"].format(n=keys.index(cover.section) + 1, sheet=target.title))
        link.hyperlink = Hyperlink(ref=link.coordinate, location=f"'{target.title}'!A1")
        link.font = Font(name=sans, bold=True, color=K.PRIMARY, underline="single")
        ws.row_dimensions[row].height = 26
    row += 2
    ws.cell(row, 1, r["defaults"]).font = heading
    row += 1
    ws.cell(row, 1, r["defaults_lead"] if rep["defaults"] else r["no_defaults"]).font = muted
    if rep["defaults"]:
        row += 1
        header_row(ws, row, [r["field"], w["value"]])
        for label, value in rep["defaults"]:
            row += 1
            ws.cell(row, 1, label).font = body
            ws.cell(row, 2, _cell(value)).font = strong
    row += 2
    ws.cell(row, 1, x["standalone_xlsx"]).font = muted
    for col, width in zip("ABCDE", (34, 18, 26, 52, 28), strict=True):
        ws.column_dimensions[col].width = width

    # Appendix: the full tables, as the PDF ends.
    rt = wb.create_sheet(w["result"][:31])
    header_row(rt, 1, [w["section"], w["item"], w["per_piece"], w["per_order"], w["per_time"], w["unit"]])
    for row_ in table_rows(view, lang, units):
        _append_numbers(rt, row_)
    hc = wb.create_sheet(w["head_comparison"][:31])
    header_row(hc, 1, head_columns(lang, view))
    for row_ in head_rows(view, lang) or [no_heads_row(view, lang)]:
        _append_numbers(hc, row_)
    st = wb.create_sheet(w["settings"][:31])
    header_row(st, 1, [w["setting"], w["value"], w["unit"], w["source"], w["flags"]])
    for row_ in settings_rows(view, lang):
        _append_numbers(st, row_)
    wn = wb.create_sheet(w["warnings"][:31])
    header_row(wn, 1, [w["row"], w["message"]])
    for row_ in warning_rows(view, lang) or [[w["none"], ""]]:
        wn.append(_safe(row_))
    for sheet in (rt, hc, st, wn):
        for col in sheet.columns:
            width = max(len(str(c.value or "")) for c in col)
            sheet.column_dimensions[col[0].column_letter].width = min(max(10, width + 2), 70)
            for c in col[1:]:
                c.font = body
    # Every formula also stores its last calculated value, as a spreadsheet program saves it, so a previewer that
    # does not calculate (a file browser's or a mail program's quick look) shows the numbers and sentences; a program
    # that calculates recalculates on open.
    wb.calculation.fullCalcOnLoad = True
    cached = _cached_values(wb, statics)
    buf = io.BytesIO()
    wb.save(buf)
    return _with_cached_values(buf.getvalue(), wb, cached)


_XL_REF = re.compile(r'"(?:[^"]|"")*"|([A-Za-z_][A-Za-z0-9_.]*)(\s*\()?')


def _xl_round(value: float, places: int) -> float:
    """Excel's ROUND (halves away from zero, on the value read to 15 significant digits): the one rounding rule every
    shown number follows (mathview.rounded)."""
    return mathview.rounded(value, int(places))


def _cached_values(wb, statics: dict[tuple[str, str], str]) -> dict[tuple[str, str], float | str]:
    """The value each formula cell shows, worked out here: a live sentence takes the words it stands for, and a
    number is calculated from the named cells and cells it reads, with the few functions the workbook uses. A
    formula this cannot work out is left without a stored value, and a spreadsheet program still calculates it."""
    named = {}
    for code, dn in wb.defined_names.items():
        sheet, _, ref = dn.attr_text.rpartition("!")
        named[code] = (sheet.strip("'"), ref.replace("$", ""))
    functions = {"ROUND": "_round", "ROUNDUP": "_roundup", "MAX": "max", "MIN": "min", "ABS": "abs"}
    memo: dict[tuple[str, str], float | None] = {}

    def number(sheet: str, coord: str, depth: int = 0) -> float | None:
        key = (sheet, coord)
        if key in memo:
            return memo[key]
        memo[key] = None
        value = wb[sheet][coord].value
        if isinstance(value, bool) or value is None:
            result = None
        elif isinstance(value, (int, float)):
            result = float(value)
        elif isinstance(value, str) and value.startswith("=") and depth < 200:
            result = evaluate(sheet, value[1:], depth + 1)
        else:
            result = None
        memo[key] = result
        return result

    def evaluate(sheet: str, expr: str, depth: int) -> float | None:
        out, ok = [], True

        def swap(m: re.Match) -> str:
            nonlocal ok
            word, call = m.group(1), m.group(2)
            if word is None:          # a string: not a number
                ok = False
                return ""
            if call:
                if word.upper() not in functions:
                    ok = False
                return functions.get(word.upper(), word) + "("
            if word in named:
                v = number(*named[word], depth)
            elif re.fullmatch(r"[A-Z]{1,3}\d+", word):
                v = number(sheet, word, depth)
            else:
                v = None
            if v is None:
                ok = False
                return "0"
            return repr(v)

        text = _XL_REF.sub(swap, expr)
        if not ok or "&" in text or '"' in text:
            return None
        try:
            result = eval(text, {"__builtins__": {}, "max": max, "min": min, "abs": abs,  # noqa: S307
                                 "_round": _xl_round,
                                 "_roundup": lambda v, p: math.copysign(math.ceil(abs(v) * 10 ** int(p) - 1e-9),
                                                                        v) / 10 ** int(p)})
        except Exception:  # noqa: BLE001
            return None
        return float(result) if isinstance(result, (int, float)) else None

    cached: dict[tuple[str, str], float | str] = {}
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if cell.data_type != "f":
                    continue
                key = (ws.title, cell.coordinate)
                if key in statics:
                    cached[key] = statics[key]
                else:
                    v = number(ws.title, cell.coordinate)
                    if v is not None:
                        cached[key] = v
    return cached


def _with_cached_values(data: bytes, wb, cached: dict[tuple[str, str], float | str]) -> bytes:
    """Write each formula's stored value into the saved workbook, where openpyxl leaves it empty."""
    import zipfile
    from xml.sax.saxutils import escape

    source = zipfile.ZipFile(io.BytesIO(data))
    out = io.BytesIO()
    target = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
    sheet_of = {f"xl/worksheets/sheet{i + 1}.xml": ws.title for i, ws in enumerate(wb.worksheets)}
    cell_re = re.compile(r'<c r="([A-Z]+\d+)"([^>]*)><f>(.*?)</f><v\s*/></c>', re.S)
    for item in source.infolist():
        content = source.read(item.filename)
        title = sheet_of.get(item.filename)
        if title is not None:
            def fill(m: re.Match) -> str:
                value = cached.get((title, m.group(1)))
                if value is None:
                    return m.group(0)
                if isinstance(value, str):
                    return f'<c r="{m.group(1)}"{m.group(2)} t="str"><f>{m.group(3)}</f><v>{escape(value)}</v></c>'
                return f'<c r="{m.group(1)}"{m.group(2)}><f>{m.group(3)}</f><v>{value!r}</v></c>'
            content = cell_re.sub(fill, content.decode("utf-8")).encode("utf-8")
        target.writestr(item, content)
    target.close()
    return out.getvalue()


_NUMBER_TEXT = re.compile(r"^-?\d{1,3}(,\d{3})*(\.\d+)?$|^-?\d+(\.\d+)?$")


def _append_numbers(ws, row: list):
    """Append a table row with its numbers stored as numbers, keeping the decimals and thousands separator the page
    shows as the cell's number format; text stays text (and text that looks like a formula stays harmless)."""
    ws.append(_safe(row))
    for cell in ws[ws.max_row]:
        text = cell.value
        if isinstance(text, str) and _NUMBER_TEXT.match(text):
            places = len(text.split(".")[1]) if "." in text else 0
            grouping = "#,##0" if "," in text else "0"
            cell.value = float(text.replace(",", ""))
            cell.number_format = grouping + ("." + "0" * places if places else "")


NUMBER_FORMAT = {"rate": "#,##0.0", "time": "#,##0.00", "people": "#,##0", "cycle": "#,##0.00", "materials": "#,##0",
                 "cost": "#,##0.00"}


def math_codes(math) -> set[str]:
    return {f.code for step in math.steps for f in step["formulas"]}


def _settings_by_name(view: dict) -> dict:
    return {row["name"]: row for row in view["settings"]}


def _xl_text(template: str, **codes) -> str:
    """A sentence as a spreadsheet text expression, for use inside an IF: each {name} is the cell expression given
    (written with two decimals, as the page shows hours and minutes), a plain value stays text."""
    pieces = []
    for literal, name, _spec, _conv in string.Formatter().parse(template):
        if literal:
            pieces.append('"' + literal.replace('"', '""') + '"')
        if name is None:
            continue
        value = codes[name]
        if name in ("due",):
            pieces.append('"' + str(value).replace('"', '""') + '"')
        elif name == "days":
            pieces.append(f"FIXED({value},0)")
        else:
            pieces.append(f"FIXED({value},2)")
    return "&".join(pieces)


def pdf_report(view: dict, lang: str, units: str) -> report_kit.Report:
    """The report's content: a cover with one line per answer, then four sections that each stand alone (Capacity,
    Cycle time, Materials, Cost), then the full tables. The layout is report_kit's; only the words and numbers are
    embroidery's."""
    K, w, x = report_kit, WORDS[lang], SECTIONS[lang]
    rep = report(view, lang, units)
    r = rep["words"]
    out = view["output"]
    used = out["inputs_used"]
    lists = view.get("lists") or {}
    defaults = set(out.get("defaults_used", []))
    settings = _settings_by_name(view)
    n, b, m, c = out["needle"], out["bobbin"], out["machine"], out["capacity"]
    shows_costs = view["shows_costs"] and "cost" in out

    def named(list_key: str, item_id) -> dict:
        return next((row for row in lists.get(list_key, []) if row["id"] == item_id), {"name": str(item_id)})

    def head_word(count) -> str:
        return x["head"] if count == 1 else x["heads"]

    # The XLSX writes each sentence as a formula on the workbook's named cells, so a changed input changes the words
    # too; L builds those, and a name the workbook lacks falls back to the typed words.
    L = K.live

    def head_words(code: str) -> tuple[str, None]:
        return (f'IF({code}=1,"{x["head"]}","{x["heads"]}")', None)

    from_file = set(out.get("from_file", []))
    typed_over = set(out.get("typed_over_file", []))
    from_picture = set(out.get("from_picture", []))
    typed_over_picture = set(out.get("typed_over_picture", []))

    def inp(label: str, name: str, value: str, live: K.Live | None = None) -> K.Condition:
        tags = ([x["default"]] if name in defaults else [x["from_file"]] if name in from_file
                else [x["typed_over_file"].format(n=_num(used["design_file"][name], 0))] if name in typed_over
                else [x["from_picture"]] if name in from_picture
                else [x["typed_over_picture"].format(n=_num(picture_guess(view, name), 0))]
                if name in typed_over_picture else [])
        return K.Condition(label, value, tags, live=live)

    def setting(name: str, value: str | None = None, code: str | None = None) -> K.Condition:
        row = settings.get(name)
        label = SETTINGS[lang].get(name, name)
        if row is None:
            return K.Condition(label, value or "")
        unit = UNIT_WORDS[lang].get(row["unit"], row["unit"])
        live_ = L("{v} " + unit if unit else "{v}", v=(code, None)) if code else None
        v = row["value"]
        if value is None:
            if isinstance(v, bool):
                value = x["on"] if v else x["off"]
            elif isinstance(v, (int, float)):
                value = f'{plain(v, name not in YEAR_SETTINGS)} {unit}'.strip()
            else:
                value = CHOICE_WORDS[lang].get(v, str(v))
        tags = []
        if row["one_run"]:
            tags.append(x["one_run"])
        if row["estimated"]:
            tags.append(x["estimate"])
        return K.Condition(label, value, tags, warn=bool(row["estimated"]), live=live_)

    machine = named("machines", used["machine_id"])
    hours_tag = x["legal"].format(year=c["plan_year"]) if c["hours_source"] == "legal_max" else x["entered"]
    quantity = _num(used["quantity"], 0)
    quantity_condition = inp(x["c_quantity"], "quantity", x["pieces"].format(v=quantity),
                             L(x["pieces"], v=("quantity", 0)))
    machine_condition = inp(x["c_machine"], "machine_id", f'{m["name"]}, {m["heads"]} {head_word(m["heads"])}',
                            L("{name}, {heads} {words}", name=m["name"], heads=("heads", None),
                              words=head_words("heads")))
    speed_condition = K.Condition(x["c_speed"], x["spm"].format(v=_num(m["speed_spm"], 0)),
                                  live=L(x["spm"], v=("speed", 0)))
    # The average running speed and the setup exist from Jan 1; a result saved earlier has neither.
    running_conditions = ([setting("running_speed_percent", code="running_pct")]
                          if "running_speed_percent" in m else [])
    setup_conditions = [setting("setup_min_per_order", code="setup_min")] if "setup_min" in m else []
    per_hoop_condition = inp(x["c_per_hoop"], "pieces_per_hoop", str(used["pieces_per_hoop"]),
                             L("{v}", v=("per_hoop", None)))
    logos_condition = inp(x["c_logos"], "logos", str(used["logos"]), L("{v}", v=("logos", None)))
    stitches_condition = inp(x["c_stitches"], "stitches", _num(used["stitches"], 0), L("{v}", v=("stitches", 0)))

    op = out.get("operator")
    rt = out["rate"]
    due = out.get("due")
    values = view.get("settings_values") or {}
    heads_rows = out.get("head_comparison") or []
    picked = next((k for k, row in enumerate(heads_rows) if row["heads"] == m["heads"]), None)
    due_text = due["due_date"] if due else ""
    # Where the garment is hooped, said in words on every run with the operator model on (live in the XLSX).
    hooping_condition = None
    if op:
        hooping_condition = K.Condition(
            x["c_hooping"], x["hooping_machine"] if op["hooping"] == "machine" else x["hooping_frames"],
            live=L("{v}", v=(f'IF(on_machine=1,"{x["hooping_machine"]}","{x["hooping_frames"]}")', None)))
    # A result saved before the shift length existed (Dec 20) recorded none: the shift length and every per-shift
    # figure read "not recorded", and the rate chart, all per-shift numbers, is left out (owner, D6, Dec 23).
    no_shift = rt["shift_hours"] is None
    shift_condition = (K.Condition(SETTINGS[lang].get("shift_hours", "shift_hours"), w["not_recorded"]) if no_shift
                       else setting("shift_hours", code="shift_h"))
    hours_condition = K.Condition(x["c_hours"], f'{plain(c["machine_hours_per_week"])} h', [hours_tag],
                                  live=L("{v} h", v=("hours_week", None)))
    due_condition = (inp(x["c_due"], "due_date", due_text) if due
                     else K.Condition(x["c_due"], x["none"]))
    operator_conditions = []
    if op:
        operator_conditions = [
            setting("handling_min_per_piece", code="handling"),
            inp(x["c_per_operator"], "heads_per_operator", str(op["heads_per_operator"]),
                L("{v}", v=("per_operator", None))),
            hooping_condition,
        ]

    # 1. Rate: pieces an hour, then a shift; per head, per operator, then the whole job (owner, Dec 20)
    shift_h = "" if no_shift else plain(rt["shift_hours"])
    ns = "_no_shift" if no_shift else ""
    rate_lines = [x["rate_head" + ns].format(hour=_num(rt["per_head_hour"], 1),
                                             shift=_shift_num(rt["per_head_shift"], 1), shift_h=shift_h)]
    rate_live = [L(x["rate_head" + ns], hour=("head_pieces_hour", 1), shift=("head_pieces_shift", 1),
                   shift_h=("shift_h", None))]
    if op:
        rate_lines.append(x["rate_operator" + ns].format(per=op["heads_per_operator"],
                                                         head_word=head_word(op["heads_per_operator"]),
                                                         hour=_num(rt["per_operator_hour"], 1),
                                                         shift=_shift_num(rt["per_operator_shift"], 1)))
        rate_live.append(L(x["rate_operator" + ns], per=("per_operator", None),
                           head_word=head_words("per_operator"), hour=("op_pieces_hour", 1),
                           shift=("op_pieces_shift", 1)))
    rate_lines.append(x["rate_job" + ns].format(machine=m["name"], heads=m["heads"], head_word=head_word(m["heads"]),
                                                hour=_num(rt["per_job_hour"], 1),
                                                shift=_shift_num(rt["per_job_shift"], 1)))
    rate_live.append(L(x["rate_job" + ns], machine=m["name"], heads=("heads", None), head_word=head_words("heads"),
                       hour=("pieces_hour", 1), shift=("job_pieces_shift", 1)))
    levels = [(x["level_head"], rt["per_head_shift"])]
    if op:
        levels.append((x["level_operator"], rt["per_operator_shift"]))
    levels.append((x["level_job"], rt["per_job_shift"]))
    rate = K.Section(
        "rate", "gauge", x["rate"], x["q_rate"],
        [machine_condition, speed_condition, *running_conditions, *operator_conditions, shift_condition,
         logos_condition, per_hoop_condition],
        answer=K.Answer(x["rate_label"], _num(rt["per_head_hour"], 1), x["unit_hour"], rate_lines,
                        live_lines=rate_live),
        visuals=[] if no_shift else [
            K.BarChart(x["chart_rate"], x["chart_rate_caption"].format(shift_h=shift_h, machine=m["name"]),
                       [label for label, _ in levels], [v for _, v in levels],
                       [_num(v, 1) for _, v in levels], None, "", x["rate_axis"], label_all=True)],
    )

    # 2. Time to finish, against the due date when there is one
    time_lines = [x["time_shifts" + ns].format(shifts=_shift_num(rt["shifts_for_order"], 2), shift_h=shift_h,
                                               weeks=_num(c["weeks_for_order"], 2),
                                               hours_week=plain(c["machine_hours_per_week"]))]
    time_live = [L(x["time_shifts" + ns], shifts=("shifts_order", 2), shift_h=("shift_h", None),
                   weeks=("weeks_order", 2), hours_week=("hours_week", None))]
    time_visuals = []
    due_finish = None
    if due:
        key = "due_fits" if due["fits"] else "due_short"
        time_lines.append(x[key].format(due=due_text, days=due["days_left"], available=_num(due["hours_available"], 2),
                                        spare=_num(due["hours_spare"], 2), short=_num(-due["hours_spare"], 2)))
        time_live.append(L("{v}", v=(
            f'IF(hours_spare>=0,{_xl_text(x["due_fits"], due=due_text, days="days_left", available="hours_available", spare="hours_spare")},'
            f'{_xl_text(x["due_short"], due=due_text, days="days_left", available="hours_available", short="-hours_spare")})',
            None)))
        # The heads and people that would finish by then sit beside the due line, and again under People.
        hw = head_word(due["heads_needed"])
        due_finish = (x["due_people"].format(
            due=due_text, heads=due["heads_needed"], head_word=hw, people=due["people_needed"],
            people_word=x["unit_person"] if due["people_needed"] == 1 else x["unit_people"]) if op
            else x["due_heads"].format(due=due_text, heads=due["heads_needed"], head_word=hw))
        time_lines.append(due_finish)
        time_live.append(None)
        # The bar measures the order against the hours to the due date; each part is named for what it is.
        order_h, avail = m["hours_per_order"], due["hours_available"]
        if due["fits"]:
            parts = [(x["order_needs"], order_h, f'{_num(order_h, 2)} h', K.CHART_1),
                     (x["to_spare"], due["hours_spare"], f'{_num(due["hours_spare"], 2)} h', K.CHART_2)]
            breakdown = [(x["hours_to_due"].format(due=due_text), f'{_num(avail, 2)} h')]
        else:
            parts = [(x["hours_to_due"].format(due=due_text), avail, f'{_num(avail, 2)} h', K.CHART_1),
                     (x["short"], -due["hours_spare"], f'{_num(-due["hours_spare"], 2)} h', K.WARN_LINE)]
            breakdown = [(x["order_needs"], f'{_num(order_h, 2)} h')]
        time_visuals.append(K.Split(x["chart_due"], x["chart_due_caption"], parts, breakdown))
        time_lines.append(x["bar_due"].format(hours=_num(order_h, 2), available=_num(avail, 2), due=due_text))
        time_live.append(L(x["bar_due"], hours=("hours_order", 2), available=("hours_available", 2), due=due_text))
        ticks = (order_h, avail, True)
    else:
        time_lines.append(x["bar_week"].format(hours=_num(m["hours_per_order"], 2), week=_num(c["machine_hours_per_week"], 1),
                                               machine=m["name"], heads=m["heads"], head_word=head_word(m["heads"])))
        time_live.append(L(x["bar_week"], hours=("hours_order", 2), week=("hours_week", 1), machine=m["name"],
                           heads=("heads", None), head_word=head_words("heads")))
        ticks = (m["hours_per_order"], c["machine_hours_per_week"], False)
    time = K.Section(
        "time", "clock", x["time"],
        (x["q_time_due"] if due else x["q_time"]).format(quantity=quantity, machine=m["name"], due=due_text),
        [quantity_condition, due_condition, machine_condition, hours_condition, *setup_conditions, shift_condition],
        answer=K.Answer(x["time_label"], _num(m["hours_per_order"], 2), x["unit_hours"], time_lines,
                        ticks=ticks, live_lines=time_live),
        visuals=time_visuals,
    )

    # 3. People and heads: who the machine needs, which side sets the pace, and what the due date would take
    if op:
        people_word = x["unit_person"] if op["people_needed"] == 1 else x["unit_people"]
        people_lines = [
            x["people_ops"].format(operators=_num(op["operators_exact"], 2), heads=m["heads"],
                                   head_word=head_word(m["heads"]), per=op["heads_per_operator"],
                                   per_word=head_word(op["heads_per_operator"])),
            rep["answer"]["limit"],
            (x["wait_not_recorded"] if op.get("head_wait_min") is None
             else x["wait_line"].format(wait=_num(op["head_wait_min"], 2)) if op["head_wait_min"] > 1e-9
             else x["wait_none"]),
            rep["answer"]["hooping"],
        ]
        people_live = [
            L(x["people_ops"], operators=("operators", 2), heads=("heads", None), head_word=head_words("heads"),
              per=("per_operator", None), per_word=head_words("per_operator")),
            L(x["limit_line"],
              limit=(f'IF(head_min_operator>=head_min_machine,"{x["limit_operator"]}","{x["limit_machine"]}")', None),
              per_operator_week=("op_pieces_week", 1)),
            L("{v}", v=(f'IF(head_wait>0,{_xl_text(x["wait_line"], wait="head_wait")},"{x["wait_none"]}")', None)),
            L("{v}", v=(f'IF(on_machine=1,"{x["hooping_machine_line"]}","{x["hooping_frames_line"]}")', None)),
        ]
        if m["heads"] < op["heads_per_operator"]:
            people_lines.append(x["shared_line"].format(per=op["heads_per_operator"], heads=m["heads"],
                                                        here=(x["shared_here_one"] if m["heads"] == 1
                                                              else x["shared_here"].format(heads=m["heads"])),
                                                        rest=op["heads_per_operator"] - m["heads"],
                                                        operators=_num(op["operators_exact"], 2)))
            people_live.append(None)
        people_answer = (x["people_label"], str(op["people_needed"]), people_word)
    else:
        people_lines, people_live = [x["model_off"]], [None]
        people_answer = (x["heads_label"], str(m["heads"]), x["unit_heads"] if m["heads"] != 1 else x["head"])
    if due_finish:
        people_lines.append(due_finish)
        people_live.append(None)
    people = K.Section(
        "people", "users", x["people"],
        (x["q_people_due"] if due else x["q_people"]).format(machine=m["name"], due=due_text),
        [machine_condition, *operator_conditions, due_condition, hours_condition,
         inp(x["c_compare"], "compare_heads", recorded(used.get("compare_heads"), str, lang),
             L("{v}", v=("row_heads", None)))],
        answer=K.Answer(*people_answer, people_lines, live_lines=people_live),
        # A result saved before the heads were compared (Dec 16) recorded none: its chart is left out with that line.
        visuals=[] if not heads_rows else [K.BarChart(
            x["chart_heads"],
            (x["chart_heads_caption_one"] if len(heads_rows) == 1 else x["chart_heads_caption"]).format(
                n=len(heads_rows), n_word=head_word(len(heads_rows)), machine=m["name"], heads=m["heads"],
                head_word=head_word(m["heads"])),
            [str(row["heads"]) for row in heads_rows], [row["pieces_per_week"] for row in heads_rows],
            [_num(row["pieces_per_week"], 0) for row in heads_rows], picked, x["heads_axis"])],
    )

    # 4. Logo and order: what one logo takes on the machine
    stops_min = m["cycle_min"] - m["sew_min"]
    # A single head hooped on the machine is hooped inside the operator's handling, so its cycle has no hoop change.
    hooped = bool(op) and op["hooping"] == "machine"
    # With the operator model on, minutes per piece follow the slower of machine and operator, so the line says which.
    cycle_key = "cycle_line_paced" if op else "cycle_line"
    limit_word = ({"pace": x["pace_operator"] if op["limited_by"] == "operator" else x["pace_machine"]}
                  if op else {})
    limit_live = ({"pace": (f'IF(head_min_operator>=head_min_machine,"{x["pace_operator"]}","{x["pace_machine"]}")',
                            None)} if op else {})
    per_hoop = used["pieces_per_hoop"]
    # From Jan 1 one cycle trims every piece in the hoop; earlier results trimmed one.
    cycle_trims = used["trims"] * per_hoop if "cycle_stitches" in m else used["trims"]
    breakdown = [
        (x["color_changes"].format(n=m["color_changes"], s=plain(values.get("color_change_s", 0))),
         f'{_num(m["color_changes"] * values.get("color_change_s", 0) / 60, 2)} min'),
        (x["trims"].format(n=cycle_trims, s=plain(values.get("trim_s", 0))),
         f'{_num(cycle_trims * values.get("trim_s", 0) / 60, 2)} min'),
    ] + ([] if hooped else [(x["frame_change"] if op else x["hoop_change"],
                             f'{_num(values.get("hoop_change_s", 0) / 60, 2)} min')]) + [(x[e["event"]], f'{_num(e["seconds"] / 60, 2)} min') for e in m["optional_events"]]
    events = [x[e["event"]] for e in m["optional_events"]]
    # The design file's name and its size as two conditions, so a long name never pushes the size's unit onto a line
    # of its own. A number typed over the file's carries the file's own number in its mark.
    design = used.get("design_file")
    file_conditions = []
    if design:
        file_conditions = [K.Condition(x["c_design_file"], design["name"] or "DST"),
                           K.Condition(x["c_design_size"], design_size(design, units))]
    # A picture the same way, with its range: an estimate, marked as one.
    pic, est = used.get("picture"), out.get("picture")
    if pic and est:
        file_conditions = [K.Condition(x["c_picture"], pic["name"] or pic["format"]),
                           K.Condition(x["c_design_size"], design_size(est, units)),
                           K.Condition(x["c_picture_range"], picture_range_line(view, lang), [x["estimate"]])]
    cycle_conditions = [
        *file_conditions,
        stitches_condition,
        inp(x["c_colors"], "colors", str(used["colors"]), L("{v}", v=("colors", None))),
        inp(x["c_trims"], "trims", str(used["trims"]), L("{v}", v=("trims", None))),
        logos_condition,
        quantity_condition,
        due_condition,
        machine_condition,
        speed_condition,
        *running_conditions,
        setting("color_change_s", code="cc_s"), setting("trim_s", code="trim_s"),
        *([setting("handling_min_per_piece", code="handling")] if hooped else [setting("hoop_change_s", code="hoop_s")]),
        *([hooping_condition] if op else []),
        K.Condition(x["c_events"], ", ".join(events) if events else x["none"]),
        per_hoop_condition,
    ]
    if m["optional_events"] and any(e["event"] == "bobbin_change" for e in m["optional_events"]):
        cc = out["cross_check"]
        typed = cc.get("bobbin_change_source") == "typed"
        cycle_conditions.append(K.Condition(x["c_bobbin_life"], _num(cc["bobbin_change_every_st"], 0),
                                            [x["typed"] if typed else x["calculated"]],
                                            live=L("{v}", v=("bobbin_typed" if typed else "bobbin_lasts", 0))))
    # Sewing and stops add up to the cycle as shown (one rule for parts of a total, Dec 23); no figure changes.
    # Sewing is also the math view's own figure, so it keeps its own rounding and stops take the gap (sweep, Dec 23).
    (sew_shown, sew_expr), (stops_shown, stops_expr) = shown_parts(
        m["cycle_min"], "cycle_min", [(m["sew_min"], "sew_min"), (stops_min, "cycle_min-sew_min")],
        keep=frozenset({0}))
    cycle = K.Section(
        "cycle", "palette", x["logo"], x["q_logo"], cycle_conditions,
        answer=K.Answer(x["cycle_label"], _num(m["cycle_min"], 2), x["min_cycle"],
                        [x[cycle_key].format(per_piece=_num(m["min_per_piece"], 3), pieces=per_hoop,
                                             piece_word=x["piece"] if per_hoop == 1 else x["pieces_word"],
                                             heads=m["heads"], head_word=head_word(m["heads"]), **limit_word),
                         x["cycle_split"].format(sew=_num(sew_shown, 2), stops=_num(stops_shown, 2))],
                        live_lines=[
                            L(x[cycle_key], per_piece=("min_piece", 3), pieces=("per_hoop", None),
                              piece_word=(f'IF(per_hoop=1,"{x["piece"]}","{x["pieces_word"]}")', None),
                              heads=("heads", None), head_word=head_words("heads"), **limit_live),
                            L(x["cycle_split"], sew=(sew_expr, 2), stops=(stops_expr, 2))]),
        visuals=[K.Split(x["chart_cycle"], cycle_caption(x, m, "chart_cycle_caption_hooped" if hooped else
                                                          "chart_cycle_caption_frames" if op else "chart_cycle_caption"),
                         [(x["sewing"], m["sew_min"], f'{_num(sew_shown, 2)} min', K.CHART_1),
                          (x["stops"], stops_min, f'{_num(stops_shown, 2)} min', K.CHART_2)], breakdown)],
    )

    # 3. Materials
    item = named("thread_items", used["thread_item_id"])
    bobbin = named("bobbins", used["bobbin_id"])
    hoop = named("hoops", used["hoop_id"])
    supply = settings.get("stabilizer_supply", {}).get("value")
    supply_text = (x["sheets"].format(l=plain(values.get("stabilizer_sheet_length_in", 0)),
                                      w=plain(values.get("stabilizer_sheet_width_in", 0)))
                   if supply == "sheet" else x["rolls"].format(w=plain(values.get("stabilizer_roll_width_in", 0))))
    icons = {"cones_up": "needle_thread", "bobbins_up": "spiral"}
    tiles = []
    for mat in rep["materials"]:
        if mat["code"].startswith("cost"):
            continue
        icon = icons.get(mat["code"], "package" if mat["code"].endswith("_t") else "stack")
        to_buy = f'{mat["to_buy"]:,}' if isinstance(mat["to_buy"], int) else str(mat["to_buy"])
        detail = f'{r["exact"]} {mat["exact"]}' + (f' · {mat["detail"]}' if mat["detail"] else "")
        tiles.append(K.Tile(icon, mat["label"], to_buy, detail))
    stabilizer_tile = tiles[2] if len(tiles) > 2 else None
    materials = K.Section(
        "materials", "needle_thread", x["materials"], x["q_materials"],
        [stitches_condition,
         logos_condition,
         quantity_condition,
         inp(x["c_thread"], "thread_item_id", f'{item["name"]}, {item.get("tex", "")} tex',
             L("{name}, {tex} tex", name=item["name"], tex=("tex", None))),
         K.Condition(x["c_thread_waste"], f'{item.get("waste_percent", "")} %', live=L("{v} %", v=("waste", None))),
         setting("needle_mm_per_stitch", code="needle_mm"),
         inp(x["c_bobbin"], "bobbin_id", f'{bobbin["name"]}, {bobbin.get("length_m", "")} m',
             L("{name}, {v} m", name=bobbin["name"], v=("bobbin_len", None))),
         setting("bobbin_mm_per_stitch", code="bobbin_mm"), setting("bobbin_waste_percent", code="bobbin_waste"),
         inp(x["c_hoop"], "hoop_id", f'{hoop["name"]}, {hoop.get("length_in", "")} × {hoop.get("width_in", "")} in',
             L("{name}, {l} × {w} in", name=hoop["name"], l=("hoop_len", None), w=("hoop_wid", None))),
         setting("cut_margin_in", code="margin"),
         K.Condition(x["c_supply"], supply_text, setting("stabilizer_supply").tags),
         inp(x["c_layers"], "layers", str(used["layers"]), L("{v}", v=("layers", None))),
         setting("stabilizer_waste_percent", code="mat_waste"),
         inp(x["c_topping"], "topping", r["yes"] if used["topping"] else r["no"])],
        tiles=tiles, notes=[x["materials_note"]],
    )

    # The embroidery floor's order (owner, Dec 20): rate, time, people, then the logo and order, then what to buy.
    sections = [rate, time, people, cycle, materials]
    stabilizer_code = next((mat["code"] for mat in rep["materials"][2:3]), None)
    if due:
        time_key = ("cover_time_fits" if due["fits"] else "cover_time_short") + ns
        time_detail = x[time_key].format(shifts=_shift_num(rt["shifts_for_order"], 2), due=due_text,
                                         spare=_num(due["hours_spare"], 2), short=_num(-due["hours_spare"], 2))
        time_detail_live = L("{v}", v=(
            f'IF(hours_spare>=0,{_xl_text(x["cover_time_fits" + ns], shifts="shifts_order", due=due_text, spare="hours_spare")},'
            f'{_xl_text(x["cover_time_short" + ns], shifts="shifts_order", due=due_text, short="-hours_spare")})', None))
    else:
        time_detail = x["cover_time" + ns].format(shifts=_shift_num(rt["shifts_for_order"], 2), shift_h=shift_h,
                                                  weeks=_num(c["weeks_for_order"], 2))
        time_detail_live = L(x["cover_time" + ns], shifts=("shifts_order", 2), shift_h=("shift_h", None),
                             weeks=("weeks_order", 2))
    if op:
        people_cover = K.CoverLine(
            "users", x["people"], str(op["people_needed"]),
            x["person_unit"] if op["people_needed"] == 1 else x["people_unit"],
            x["cover_people"].format(operators=_num(op["operators_exact"], 2), heads=m["heads"],
                                     head_word=head_word(m["heads"]),
                                     limit=x["limit_operator"] if op["limited_by"] == "operator" else x["limit_machine"]),
            "people",
            live_detail=L(x["cover_people"], operators=("operators", 2), heads=("heads", None),
                          head_word=head_words("heads"),
                          limit=(f'IF(head_min_operator>=head_min_machine,"{x["limit_operator"]}",'
                                 f'"{x["limit_machine"]}")', None)))
    else:
        people_cover = K.CoverLine("users", x["people"], str(m["heads"]),
                                   x["heads_unit"] if m["heads"] != 1 else x["head"],
                                   x["cover_people_off"].format(heads=m["heads"], head_word=head_word(m["heads"])),
                                   "people")
    # The rate's three levels in the owner's order: per head, per operator (with the operator model on), whole job.
    has_op = rt.get("per_operator_hour") is not None
    rate_template = x[("cover_rate_op" if has_op else "cover_rate") + ns]
    rate_op = {"op": _num(rt["per_operator_hour"], 1)} if has_op else {}
    rate_op_live = {"op": ("op_pieces_hour", 1)} if has_op else {}
    cover = [
        K.CoverLine("gauge", x["rate"], _num(rt["per_head_hour"], 1), x["rate_label"].lower(),
                    rate_template.format(shift=_shift_num(rt["per_head_shift"], 1), job=_num(rt["per_job_hour"], 1),
                                         job_shift=_shift_num(rt["per_job_shift"], 1), **rate_op), "rate",
                    live_detail=L(rate_template, shift=("head_pieces_shift", 1), job=("pieces_hour", 1),
                                  job_shift=("job_pieces_shift", 1), **rate_op_live)),
        K.CoverLine("clock", x["time"], _num(m["hours_per_order"], 2), x["unit_hours"], time_detail, "time",
                    live_detail=time_detail_live),
        people_cover,
        K.CoverLine("palette", x["logo"], _num(m["cycle_min"], 2), x["min_cycle"],
                    x["cover_cycle"].format(per_piece=_num(m["min_per_piece"], 3), heads=m["heads"],
                                            head_word=head_word(m["heads"])), "cycle",
                    live_detail=L(x["cover_cycle"], per_piece=("min_piece", 3), heads=("heads", None),
                                  head_word=head_words("heads"))),
        K.CoverLine("needle_thread", x["materials"], f'{cones_to_buy(n)[0]:,}', x["cones_unit"],
                    x["cover_materials"].format(bobbins=f'{b["per_order_each_up"]:,}',
                                                stabilizer=(f'{stabilizer_tile.value} {stabilizer_tile.label.lower()}'
                                                            if stabilizer_tile else "")), "materials",
                    live_detail=L(x["cover_materials"].replace("{stabilizer}", "{stab_n} {stab_label}"),
                                  bobbins=("bobbins_up", 0),
                                  stab_n=(stabilizer_code, 0) if stabilizer_tile else "",
                                  stab_label=stabilizer_tile.label.lower() if stabilizer_tile else "")),
    ]

    # 4. Cost, for PowerUser and Admin only
    if shows_costs:
        cost = out["cost"]
        price = values.get("cone_price", 0)
        used_cost, bought = cost["thread_per_order_exact"], cost["thread_per_order_up"]
        sections.append(K.Section(
            "cost", "coin", x["cost"], x["q_cost"],
            [K.Condition(x["c_cones"], f'{cones_to_buy(n)[0]:,} ({r["exact"].lower()} {_num(n["cones_exact"], 2)})',
                         live=L("{up} ({exact} {e})", up=(cones_to_buy(n)[1], 0), exact=r["exact"].lower(),
                                e=("cones_exact", 2))),
             setting("cone_price", code="cone_price"),
             inp(x["c_thread"], "thread_item_id", item["name"]),
             quantity_condition],
            answer=K.Answer(x["cost_label"], _num(bought, 2), "",
                            [x["cost_line"].format(exact=_num(used_cost, 2), per_piece=_num(cost["thread_per_piece"], 4)),
                             x["cost_rate"].format(price=_num(price, 2))],
                            live_lines=[L(x["cost_line"], exact=("cost_order", 2), per_piece=("cost_piece", 4)),
                                        L(x["cost_rate"], price=("cone_price", 2))]),
            visuals=[K.Split(x["chart_cost"], x["chart_cost_caption"],
                             [(x["thread_used"], used_cost, _num(used_cost, 2), K.CHART_1),
                              (x["left_on_cones"], bought - used_cost, _num(bought - used_cost, 2), K.CHART_2)])],
        ))
        cover.append(K.CoverLine("coin", x["cost"], _num(bought, 2), x["cost_unit"],
                                 x["cover_cost"].format(cones=f'{cones_to_buy(n)[0]:,}',
                                                        per_piece=_num(cost["thread_per_piece"], 4)), "cost",
                                 live_detail=L(x["cover_cost"], cones=(cones_to_buy(n)[1], 0),
                                               per_piece=("cost_piece", 4))))

    # The math behind every number closes the report, after the sections (owner, Dec 20): the same tree the page
    # shows, every step in the order the calculation works it out.
    math_steps = []
    for step in rep["math"].steps:
        result = step["result"]
        shown = f'{mathview.show_number(result.value, result.decimals)} {result.unit}'.strip()
        math_steps.append(K.MathStep(step["title"], shown, [f.parts(lang) for f in step["formulas"]], step["note"]))

    # Solo mode has no accounts: the run was made by whoever uses this computer, so say that instead of a user name.
    # On the public demo the run was made there, not on the reader's computer.
    solo = x["meta_demo"] if view.get("on_demo") else x["meta_solo"]
    template = solo if view["run_by"] == SOLO_USER else x["meta"]
    meta = template.format(by=view["run_by"], at=local_time(view["run_at"]),
                            version=view["settings_version"], units=x["units_metric"] if units == "metric" else x["units_us"])
    words = K.Words(
        report=x["report"], answers=x["answers"], section_of=x["section_of"], go_to=x["go_to"],
        conditions=x["conditions"], answer=x["answer"], math=x["math"], math_lead=x["math_short"],
        appendix=x["appendix"], appendix_lead=x["appendix_lead"], defaults=r["defaults"],
        defaults_lead=r["defaults_lead"], no_defaults=r["no_defaults"], standalone=x["standalone"],
        # The author line and the page number take the footer's right half; the app's name, which no longer fits
        # beside the longer author line, stays on the cover's title.
        footer=f'{r["by"]} · {r["page"]}',
    )
    # The full tables in one order, as the page and the CSV and XLSX give them: the result's rows (in the sections'
    # order), the heads compared, the settings this run used, then the warnings.
    appendix = [
        K.Table(r["details"], [w["section"], w["item"], w["per_piece"], w["per_order"], w["per_time"], w["unit"]],
                table_rows(view, lang, units), [30, 64, 20, 22, 24, 16], {2, 3, 4}),
        K.Table(w["head_comparison"], head_columns(lang, view), head_rows(view, lang) or [no_heads_row(view, lang)],
                [12, 24, 28, 28, 30, 24, 22] if _with_operators(view) else [12, 26, 30, 30, 34, 26],
                set(range(len(head_columns(lang, view))))),
        K.Table(w["settings"], [w["setting"], w["value"], w["unit"], w["source"], w["flags"]],
                settings_rows(view, lang), [52, 16, 16, 34, 52], {1}),
        K.Table(w["warnings"], [w["row"], w["message"]], warning_rows(view, lang) or [[w["none"], ""]], [50, 120]),
    ]
    return K.Report(r["app"], view["name"], meta, words, cover, [(k, v) for k, v in rep["defaults"]], sections,
                    appendix, math=math_steps, math_title=x["math_all"], math_lead=x["math_all_lead"],
                    subject=subject_line(view, lang), product=about(view)[0])


def to_pdf(view: dict, lang: str, units: str) -> bytes:
    """The report: a cover with one line per answer, a section for each that stands alone, then the full tables."""
    return report_kit.render(pdf_report(view, lang, units))


def handoff(view: dict, purpose: str) -> dict:
    """The JSON hand-off file: quantities and minutes only, never a rate or a cost."""
    out = view["output"]
    inputs = view["inputs"]
    sources = {s["name"]: s["source"] for s in view["settings"]}
    bobbin_waste = next((s["value"] for s in view["settings"] if s["name"] == "bobbin_waste_percent"), None)
    materials = []
    n = out["needle"]
    for item in n["items"]:
        materials.append({"item": f'Needle thread: {item["name"]} ({item["color"]})', "unit": "lb",
                          "quantity": item["per_order_lb"], "waste_percent": item["waste_percent"], "source": "derived"})
        # With no per-color rows there is one item, and it needs a cone for each color (owner, Jan 1).
        materials.append({"item": f'Needle thread cones: {item["name"]} ({item["color"]})', "unit": "cones",
                          "quantity": item["cones_up"] if n["counted_per_color"] else cones_to_buy(n)[0], "waste_percent": item["waste_percent"], "source": "derived"})
    b = out["bobbin"]
    if b["bom_unit"] == "each":
        materials.append({"item": f'Bobbins ({b["name"]})', "unit": "each", "quantity": b["per_order_each_up"],
                          "waste_percent": bobbin_waste, "source": "derived"})
    else:
        materials.append({"item": f'Bobbin thread ({b["name"]})', "unit": "lb", "quantity": b["per_order_lb"],
                          "waste_percent": bobbin_waste, "source": "derived"})
    for key, label in (("backing", "Backing"), ("topping", "Topping")):
        s = out.get(key)
        if not s:
            continue
        prefix = "stabilizer" if key == "backing" else "topping"
        waste_source = sources.get(f"{prefix}_waste_percent", "default")
        if s["supply"] == "sheet":
            materials.append({"item": f"{label}, pre-cut sheet", "unit": "each", "quantity": s["sheets_per_order_up"],
                              "waste_percent": s["waste_percent"], "source": waste_source})
        else:
            materials.append({"item": f"{label}, roll", "unit": "yd",
                              "quantity": s["roll_length_per_order_m"] / M_PER_YD,
                              "waste_percent": s["waste_percent"], "source": waste_source})
    m = out["machine"]
    op = out.get("operator")
    # From Jan 1 the order's minutes are the pieces' plus one setup; each goes on its own line, so every line's
    # minutes are its count times its minutes per unit. A result saved earlier has no setup.
    setup = m.get("setup_min")
    run_min = m["run_min_per_order"] if setup is not None else m["min_per_order"]
    work = [{"area": "Embroidery", "step": "Embroider", "resource": m["name"], "driver": "pieces",
             "count": inputs["quantity"], "minutes_per_unit": m["min_per_piece"], "minutes": run_min,
             "source": "derived"}]
    if op:
        # The operators' time the order takes: machine minutes times the operators on the machine.
        operators = op["operators_exact"]
        work.append({"area": "Embroidery", "step": "Tend heads", "resource": "Operator", "driver": "pieces",
                     "count": inputs["quantity"], "minutes_per_unit": op["operator_min_per_piece"],
                     "minutes": run_min * operators if setup is not None else op["operator_hours_per_order"] * 60,
                     "source": "derived"})
    if setup:
        work.append({"area": "Embroidery", "step": "Set up", "resource": m["name"], "driver": "orders", "count": 1,
                     "minutes_per_unit": setup, "minutes": setup, "source": "estimated"})
        if op:
            work.append({"area": "Embroidery", "step": "Set up", "resource": "Operator", "driver": "orders",
                         "count": 1, "minutes_per_unit": setup * operators, "minutes": setup * operators,
                         "source": "estimated"})
    flags = []
    costs = cost_settings()
    estimated = [s["name"] for s in view["settings"] if s["estimated"] and s["name"] not in costs]
    if estimated:
        flags.append("Estimated until verified: " + ", ".join(SETTINGS["en"].get(n, n) for n in estimated))
    if any(n not in costs for n in view["one_run_changes"]):
        flags.append("Changed for this run only: " + ", ".join(SETTINGS["en"].get(n, n) for n in view["one_run_changes"] if n not in costs))
    if out["inputs_used"].get("design_file"):
        read = from_file_line(view, "en")
        flags.append(f'Read from the design file {out["inputs_used"]["design_file"]["name"]}: {read}' if read
                     else f'Design file {out["inputs_used"]["design_file"]["name"]}: no logo input holds its numbers now')
        typed = typed_over_line(view, "en")
        if typed:
            flags.append(f"Typed over the design file: {typed}")
    if out["inputs_used"].get("picture") and out.get("picture"):
        pic = out["inputs_used"]["picture"]
        flags.append(f'Estimated from the picture {pic["name"] or pic["format"]}: {picture_range_line(view, "en")}')
        read = from_picture_line(view, "en")
        if read:
            flags.append(f"From the picture's estimate: {read}")
        typed = typed_over_picture_line(view, "en")
        if typed:
            flags.append(f"Typed over the picture's estimate: {typed}")
    flags += [warning_text("en", x) for x in out["warnings"]]
    # A result saved before the operator model (Dec 20) recorded no operator time; the file says so, so a missing
    # "Tend heads" line is never read as an operator model switched off.
    if "operator_model_on" not in (view.get("settings_values") or {}):
        flags.append("Not recorded: operator time (saved before the operator model)")
    return {
        "format_version": FORMAT_VERSION,
        "conventions_version": CONVENTIONS_VERSION,
        "calculator": "embroidery-calculator",
        "app_version": __version__,
        "purpose": purpose,
        "created_at": datetime.fromisoformat(view["run_at"]).isoformat(timespec="seconds"),
        "settings_version": view["settings_version"],
        "order": {"name": shown_name(view["name"], "en", view["id"]), "quantity": inputs["quantity"], "unit": "pieces"},
        "work_lines": work,
        "material_lines": materials,
        "flags": flags,
    }


def json_bytes(body: dict) -> bytes:
    return json.dumps(body, indent=2, ensure_ascii=False).encode("utf-8")
