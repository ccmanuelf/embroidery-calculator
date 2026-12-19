"""Exports: copies of a saved result as CSV, XLSX, PDF and the JSON hand-off file.

The CSV, XLSX and PDF carry a cost section only when the result view does,
which it does only for PowerUser and Admin. The hand-off file never carries a
rate or a cost, whoever exports it (conventions note v1.1, section 6).
"""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Font

from pathlib import Path

from app import __version__, mathview
from app.defaults import cost_settings
from app.labels import REPORT, SETTINGS, SOURCES, WORDS, warning_text

CONVENTIONS_VERSION = "1.1"
FORMAT_VERSION = 1
M_PER_YD = 0.9144
M_PER_IN = 0.0254


def _num(value: float, places: int) -> str:
    """Rounded half away from zero, as the page rounds (Intl.NumberFormat), so 15.625 shows as 15.63 in both."""
    exact = Decimal(repr(value)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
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


def table_rows(view: dict, lang: str, units: str) -> list[list[str]]:
    """Section, item, per piece, per order, unit. Numbers rounded only here, for showing."""
    w = WORDS[lang]
    u = Units(units)
    out = view["output"]
    rows: list[list[str]] = []
    n = out["needle"]
    for item in n["items"]:
        label = f'{w["needle"]}: {item["name"]} ({item["color"]}, tex {item["tex"]:g})'
        pp, unit = u.length(item["per_piece_m"])
        po, _ = u.length(item["per_order_m"])
        rows.append([w["bom"], f'{label}, {w["length"].lower()}', pp, po, unit])
        rows.append([w["bom"], f'{label}, {w["weight"].lower()}', _num(item["per_piece_lb"], 6),
                     _num(item["per_order_lb"], 4), "lb"])
        rows.append([w["bom"], f'{label}, {w["weight"].lower()}', _num(item["per_piece_g"], 3),
                     _num(item["per_order_g"], 1), "g"])
        if n["counted_per_color"]:
            rows.append([w["bom"], f'{label}, {w["cones_exact"].lower()}', "", _num(item["cones_exact"], 2), w["u_cones"]])
            rows.append([w["bom"], f'{label}, {w["cones_up"].lower()}', "", str(item["cones_up"]), w["u_cones"]])
    rows.append([w["bom"], w["cones_exact"], _num(n["cones_per_piece"], 4), _num(n["cones_exact"], 2), w["u_cones"]])
    rows.append([w["bom"], w["cones_up"], "", str(n["cones_up"]), w["u_cones"]])
    if not n["counted_per_color"]:
        rows.append([w["bom"], w["cones_min"], "", str(n["cones_at_least_by_colors"]), w["u_cones"]])

    b = out["bobbin"]
    label = f'{w["bobbin"]} ({b["name"]})'
    pp, unit = u.length(b["per_piece_m"])
    po, _ = u.length(b["per_order_m"])
    rows.append([w["bom"], f'{label}, {w["length"].lower()}', pp, po, unit])
    rows.append([w["bom"], f'{label}, {w["weight"].lower()}', _num(b["per_piece_lb"], 6), _num(b["per_order_lb"], 4), "lb"])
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
            po, unit = u.length(s["roll_length_per_order_m"])
            rows.append([w["bom"], f'{name}, {w["roll_length"].lower()}', "", po, unit])
            rows.append([w["bom"], f'{name}, {w["rolls_exact"].lower()}', "", _num(s["rolls_exact"], 2), w["u_rolls"]])
            rows.append([w["bom"], f'{name}, {w["rolls_up"].lower()}', "", str(s["rolls_up"]), w["u_rolls"]])
            rows.append([w["bom"], f'{name}, {w["offcut"].lower()}', _num(s["offcut_percent"], 1), "", "%"])
        area, au = u.area(s["area_used_per_order_m2"])
        rows.append([w["bom"], f'{name}, {w["area_used"].lower()}', "", area, au])
        if "grams_per_order" in s:
            rows.append([w["bom"], f'{name}, {w["grams"].lower()}', "", _num(s["grams_per_order"], 1), "g"])

    m = out["machine"]
    c = out["capacity"]
    rows.append([w["crp"], f'{w["cycle"]} ({m["name"]}, {m["heads"]} {w["head"] if m["heads"] == 1 else w["heads"]})', _num(m["cycle_min"], 3), "", w["minutes"]])
    rows.append([w["crp"], w["machine_minutes"], _num(m["min_per_piece"], 3), _num(m["min_per_order"], 1), w["minutes"]])
    rows.append([w["crp"], w["machine_hours"], "", _num(m["hours_per_order"], 2), w["hours"]])
    rows.append([w["crp"], w["pieces_per_hour"], _num(c["pieces_per_machine_hour"], 2), "", w["pieces"]])
    hours_note = w["legal_max"] if c["hours_source"] == "legal_max" else w["entered"]
    rows.append([w["crp"], f'{w["hours_per_week"]} ({hours_note}, {c["plan_year"]})',
                 _num(c["machine_hours_per_week"], 1), "", w["hours"]])
    rows.append([w["crp"], w["pieces_per_week"], _num(c["pieces_per_week"], 1), "", w["pieces"]])

    x = out["cross_check"]
    rows.append([w["bobbin_cross_check"], w["bobbin_lasts"], "", _num(x["bobbin_lasts_stitches"], 0), w["stitches"]])
    rows.append([w["bobbin_cross_check"], w["bobbin_change_setting"], "", _num(x["bobbin_change_every_st"], 0),
                 w["stitches"]])

    if view["shows_costs"] and "cost" in out:
        k = out["cost"]
        rows.append([w["cost"], w["thread_cost"], _num(k["thread_per_piece"], 4), _num(k["thread_per_order_exact"], 2), ""])
        rows.append([w["cost"], w["thread_cost_up"], "", _num(k["thread_per_order_up"], 2), ""])
    return rows


def head_columns(lang: str) -> list[str]:
    w = WORDS[lang]
    return [w["heads_col"], w["machine_minutes"], w["pieces_per_hour"], w["pieces_per_week"],
            w["hours_for_order"], w["weeks_for_order"]]


def head_rows(view: dict, lang: str) -> list[list[str]]:
    """Capacity of the same order on 1 head up to the heads the person picked (by default the machine's own, whose row is the one the result above uses)."""
    return [[str(h["heads"]), _num(h["min_per_piece"], 3), _num(h["pieces_per_machine_hour"], 2),
             _num(h["pieces_per_week"], 1), _num(h["hours_per_order"], 2), _num(h["weeks_for_order"], 2)]
            for h in view["output"].get("head_comparison", [])]


def screen_tables(view: dict, lang: str, units: str) -> dict:
    """What the page shows for a saved result: the same rows the exports write, so the two never differ."""
    w = WORDS[lang]
    return {
        "columns": [w["section"], w["item"], w["per_piece"], w["per_order"], w["unit"]],
        "rows": table_rows(view, lang, units),
        "settings_columns": [w["setting"], w["value"], w["unit"], w["source"], w["flags"]],
        "settings": settings_rows(view, lang),
        "warnings": warning_rows(view, lang),
        "head_title": w["head_comparison"],
        "head_columns": head_columns(lang),
        "heads": head_rows(view, lang),
    }


def settings_rows(view: dict, lang: str) -> list[list[str]]:
    w = WORDS[lang]
    rows = []
    for s in view["settings"]:
        flags = []
        if s["estimated"]:
            flags.append(w["estimated"] + (f' ({s["note"]})' if s["note"] else ""))
        if s["differs_from_default"]:
            flags.append(w["differs"])
        if s["one_run"]:
            flags.append(w["one_run"])
        value = s["value"]
        shown = "" if value is None else (str(value).lower() if isinstance(value, bool) else f"{value:g}"
                                          if isinstance(value, (int, float)) else str(value))
        rows.append([SETTINGS[lang].get(s["name"], s["name"]), shown, s["unit"],
                     SOURCES[lang].get(s["source"], s["source"]), "; ".join(flags)])
    # Waste and cone length live on each thread item, so the items this result used are listed with them.
    for item in view["output"]["needle"]["items"]:
        name = f'{item["name"]} ({item["color"]})'
        rows.append([f'{name}: {w["waste"]}', f'{item["waste_percent"]:g}', "%", SOURCES[lang]["default"], ""])
        rows.append([f'{name}: {w["cone"]}', f'{item["cone_length_m"]:g}', "m", SOURCES[lang]["default"], ""])
    return rows


def warning_rows(view: dict, lang: str) -> list[list[str]]:
    return [[x["row"], warning_text(lang, x)] for x in view["output"]["warnings"]]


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


def _header(view: dict, lang: str) -> list[list[str]]:
    w = WORDS[lang]
    return [[w["result"], view["name"]], [w["run_by"], view["run_by"]], [w["run_at"], view["run_at"]],
            [w["settings_version"], str(view["settings_version"])]]


def to_csv(view: dict, lang: str, units: str) -> bytes:
    w = WORDS[lang]
    buf = io.StringIO()
    out = csv.writer(buf)
    for row in _header(view, lang):
        out.writerow(_safe(row))
    out.writerow([])
    out.writerow([w["section"], w["item"], w["per_piece"], w["per_order"], w["unit"]])
    out.writerows(map(_safe, table_rows(view, lang, units)))
    out.writerow([])
    out.writerow([w["head_comparison"]])
    out.writerow(head_columns(lang))
    out.writerows(head_rows(view, lang))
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
           "bobbin_id": "Bobbin", "compare_heads": "Heads compared, up to"},
    "es": {"stitches": "Puntadas por logo", "colors": "Colores", "quantity": "Cantidad de la orden (piezas)",
           "trims": "Cortes de hilo", "logos": "Logos por pieza", "pieces_per_hoop": "Piezas por bastidor",
           "layers": "Capas de entretela", "hoop_id": "Bastidor", "topping": "Cubridor",
           "thread_item_id": "Hilo de aguja", "machine_id": "Máquina", "bobbin_id": "Bobina",
           "compare_heads": "Cabezas comparadas, hasta"},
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
    n, b = out["needle"], out["bobbin"]
    length, lu = u.length(n["per_order_m"], 1)
    materials = [
        {"label": r["cones"], "code": "cones_up", "exact_code": "cones_exact", "to_buy": n["cones_up"],
         "exact": _num(n["cones_exact"], 2), "detail": f'{_num(n["per_order_lb"], 2)} lb · {length} {lu}'},
        {"label": r["bobbins"], "code": "bobbins_up", "exact_code": "bobbins_exact", "to_buy": b["per_order_each_up"],
         "exact": _num(b["per_order_each_exact"], 2), "detail": f'{_num(b["per_order_lb"], 2)} lb'},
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
                              "to_buy": s["rolls_up"], "exact": _num(s["rolls_exact"], 2), "detail": f"{rl} {ru}"})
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
        return r["src_default"] if name in view["output"].get("defaults_used", []) else r["src_typed"]
    if kind == "setting":
        row = next((s for s in view["settings"] if s["name"] == name), None)
        if row is None:
            return ""
        tag = SOURCES[lang].get(row["source"], row["source"])
        return tag + (f' · {WORDS[lang]["estimated"]}' if row["estimated"] else "")
    return r["src_list"] if kind == "list" else ""


def to_xlsx(view: dict, lang: str, units: str) -> bytes:
    """The report as a workbook: a summary that leads with the answer, a Math sheet of live formulas on named cells,
    then the tables. The math is built from the same tree the page shows, so the workbook and the page agree."""
    from openpyxl.styles import Alignment, Border, PatternFill, Side
    from openpyxl.workbook.defined_name import DefinedName

    w, rep = WORDS[lang], report(view, lang, units)
    r = rep["words"]
    wb = Workbook()
    sans, display = "Source Sans 3", "Archivo"
    band = PatternFill("solid", fgColor=BAND)
    answer_fill = PatternFill("solid", fgColor=ANSWER)
    line = Side(style="thin", color=BORDER)
    boxed = Border(top=line, bottom=line, left=line, right=line)
    head = Font(name=sans, bold=True, color=INK, size=11)
    body = Font(name=sans, color=INK, size=11)
    muted = Font(name=sans, color=MUTED, size=10)
    heading = Font(name=display, bold=True, color=INK, size=13)

    def header_row(ws, row: int, values: list):
        for i, v in enumerate(values, start=1):
            cell = ws.cell(row, i, v)
            cell.font, cell.fill, cell.border = head, band, boxed

    # Math sheet first in memory, so the summary can point at its named cells; it is placed second.
    mt = wb.active
    mt.title = r["math_sheet"][:31]
    summary = wb.create_sheet(r["summary"][:31], 0)
    mt.cell(1, 1, r["math"]).font = Font(name=display, bold=True, size=16, color=INK)
    mt.cell(2, 1, r["math_xlsx_lead"]).font = muted
    row = 4
    mt.cell(row, 1, r["inputs_settings"]).font = heading
    row += 1
    header_row(mt, row, [r["step"], r["name"], r["code"], w["value"], w["unit"], r["from"], ""])
    row += 1
    names: dict[str, str] = {}

    def name_cell(code: str, row: int):
        names[code] = code
        wb.defined_names[code] = DefinedName(code, attr_text=f"'{mt.title}'!$D${row}")

    math = rep["math"]
    for code, q in math.inputs.items():
        mt.cell(row, 2, q.label).font = body
        mt.cell(row, 3, code).font = Font(name="Consolas", color=SUBTLE, size=10)
        cell = mt.cell(row, 4, q.value)
        cell.font = Font(name=sans, bold=True, color=INK)
        mt.cell(row, 6, _source(q, view, lang)).font = muted
        name_cell(code, row)
        row += 1
    for i, step in enumerate(math.steps, start=1):
        row += 1
        mt.cell(row, 1, f'{i} · {step["title"]}').font = heading
        row += 1
        header_row(mt, row, [r["step"], r["name"], r["code"], w["value"], w["unit"], r["formula"], r["numbers"]])
        row += 1
        for f in step["formulas"]:
            parts = f.parts(lang)
            mt.cell(row, 1, i).font = muted
            mt.cell(row, 2, f.label).font = body
            mt.cell(row, 3, f.code).font = Font(name="Consolas", color=SUBTLE, size=10)
            expr = mathview.excel(f.term, names)
            formula = f"=ROUND({expr},{f.decimals})" if f.decimals is not None else f"={expr}"
            cell = mt.cell(row, 4, formula)
            cell.font = Font(name=sans, bold=True, color=INK)
            mt.cell(row, 5, f.unit).font = muted
            mt.cell(row, 6, mathview.as_text(parts["formula"])).font = body
            numbers = mt.cell(row, 7, mathview.as_text(parts["values"]))
            numbers.data_type = "s"  # it starts with "=", and it is text to read, not a formula
            numbers.font = muted
            for col in (6, 7):
                mt.cell(row, col).alignment = Alignment(wrap_text=True, vertical="top")
            name_cell(f.code, row)
            row += 1
    for col, width in zip("ABCDEFG", (8, 42, 24, 16, 12, 70, 60), strict=True):
        mt.column_dimensions[col].width = width

    # Summary: the answer leads, then what to buy, then the defaults it used.
    ws = summary
    ws.cell(1, 1, r["app"]).font = Font(name=display, bold=True, size=18, color=INK)
    ws.cell(2, 1, _cell(f'{w["result"]}: {view["name"]} · {w["run_by"]}: {view["run_by"]} · '
                        f'{w["run_at"]}: {view["run_at"][:16].replace("T", " ")} · '
                        f'{w["settings_version"]}: {view["settings_version"]}')).font = muted
    for rr in range(4, 8):
        for cc in range(1, 5):
            ws.cell(rr, cc).fill = answer_fill
    a = rep["answer"]
    ws.cell(4, 1, a["label"]).font = Font(name=sans, bold=True, size=12, color=MUTED)
    big = ws.cell(5, 1, "=pieces_week")
    big.font = Font(name=display, bold=True, size=28, color=INK)
    big.number_format = "#,##0.0"
    big.alignment = Alignment(horizontal="left")
    ws.cell(5, 2, a["unit"]).font = Font(name=display, bold=True, size=14, color=MUTED)
    ws.cell(6, 1, a["second"]).font = Font(name=sans, bold=True, size=11, color=MUTED)
    ws.cell(7, 1, a["week"]).font = muted
    row = 9
    ws.cell(row, 1, r["materials"]).font = heading
    row += 1
    header_row(ws, row, ["", r["to_buy"], r["exact"], r["detail"]])
    for mat in rep["materials"]:
        row += 1
        ws.cell(row, 1, mat["label"]).font = body
        ws.cell(row, 2, f'={mat["code"]}' if mat["code"] in names else mat["to_buy"]).font = Font(name=sans, bold=True, color=INK)
        ws.cell(row, 3, f'={mat["exact_code"]}' if mat["exact_code"] in names else mat["exact"]).font = body
        ws.cell(row, 4, mat["detail"]).font = muted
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
            ws.cell(row, 2, _cell(value)).font = Font(name=sans, bold=True, color=INK)
    for col, width in zip("ABCD", (40, 22, 16, 44), strict=True):
        ws.column_dimensions[col].width = width

    # The tables, as before: every result row, the heads compared, the settings used and the warnings.
    rt = wb.create_sheet(w["result"][:31])
    header_row(rt, 1, [w["section"], w["item"], w["per_piece"], w["per_order"], w["unit"]])
    for row_ in table_rows(view, lang, units):
        rt.append(_safe(row_))
    hc = wb.create_sheet(w["head_comparison"][:31])
    header_row(hc, 1, head_columns(lang))
    for row_ in head_rows(view, lang):
        hc.append(row_)
    st = wb.create_sheet(w["settings"][:31])
    header_row(st, 1, [w["setting"], w["value"], w["unit"], w["source"], w["flags"]])
    for row_ in settings_rows(view, lang):
        st.append(_safe(row_))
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
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


FONTS = Path(__file__).resolve().parent / "fonts"


class _Report(FPDF):
    def __init__(self, footer: str):
        super().__init__(orientation="P", format="Letter")
        self.footer_text = footer
        for family, style, file in (("Sans", "", "SourceSans3-Regular.ttf"), ("Sans", "B", "SourceSans3-SemiBold.ttf"),
                                    ("Display", "", "Archivo-Bold.ttf"), ("Display", "B", "Archivo-ExtraBold.ttf")):
            self.add_font(family, style, str(FONTS / file))
        self.set_auto_page_break(True, margin=16)
        self.set_margins(16, 14, 16)

    def footer(self):
        self.set_y(-11)
        self.set_font("Sans", "", 8)
        self.set_text_color(*_rgb(SUBTLE))
        self.cell(0, 5, self.footer_text.format(n=self.page_no()), align="R")


def to_pdf(view: dict, lang: str, units: str) -> bytes:
    """The report: the answer leads, then what to buy, the defaults used, the math behind every number, then the
    tables, in the visual standard's fonts and colors."""
    w, rep = WORDS[lang], report(view, lang, units)
    r = rep["words"]
    pdf = _Report(f'{r["app"]} · {r["by"]} · {r["page"]}')
    pdf.add_page()
    full = pdf.w - pdf.l_margin - pdf.r_margin

    def color(hex_: str):
        pdf.set_text_color(*_rgb(hex_))

    def heading(text: str):
        pdf.ln(4)
        pdf.set_font("Display", "", 13)
        color(INK)
        pdf.cell(0, 8, text, new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Display", "B", 18)
    color(INK)
    pdf.cell(0, 9, r["app"], new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Sans", "", 9)
    color(MUTED)
    pdf.multi_cell(0, 4.5, f'{w["result"]}: {view["name"]} · {w["run_by"]}: {view["run_by"]} · '
                           f'{w["run_at"]}: {view["run_at"][:16].replace("T", " ")} · '
                           f'{w["settings_version"]}: {view["settings_version"]}', align="L", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # The answer card.
    a = rep["answer"]
    top = pdf.get_y()
    pdf.set_fill_color(*_rgb(ANSWER))
    pdf.set_draw_color(*_rgb(BORDER))
    pdf.rect(pdf.l_margin, top, full, 38, style="DF", round_corners=True, corner_radius=3)
    pdf.set_xy(pdf.l_margin + 6, top + 4)
    pdf.set_font("Sans", "B", 11)
    color(MUTED)
    pdf.cell(0, 6, a["label"], new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(pdf.l_margin + 6)
    pdf.set_font("Display", "B", 30)
    color(INK)
    pdf.cell(pdf.get_string_width(a["value"]) + 3, 13, a["value"])
    pdf.set_font("Display", "", 13)
    color(MUTED)
    pdf.cell(0, 14, a["unit"], new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(pdf.l_margin + 6)
    pdf.set_font("Sans", "B", 10.5)
    pdf.cell(0, 5.5, a["second"], new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(pdf.l_margin + 6)
    pdf.set_font("Sans", "", 9.5)
    pdf.cell(0, 5, a["week"], new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(top + 42)

    # What to buy, as tiles.
    heading(r["materials"])
    tiles = rep["materials"]
    per_row = 3
    tile_w = (full - (per_row - 1) * 3) / per_row
    for k, mat in enumerate(tiles):
        if k % per_row == 0:
            y = pdf.get_y() if k == 0 else y + 25
            if y + 23 > pdf.h - pdf.b_margin:
                pdf.add_page()
                y = pdf.get_y()
        x = pdf.l_margin + (k % per_row) * (tile_w + 3)
        pdf.set_draw_color(*_rgb(BORDER))
        pdf.set_fill_color(255, 255, 255)
        pdf.rect(x, y, tile_w, 22, style="DF", round_corners=True, corner_radius=2)
        pdf.set_xy(x + 3, y + 2)
        pdf.set_font("Sans", "", 9)
        color(MUTED)
        pdf.cell(tile_w - 6, 5, mat["label"])
        pdf.set_xy(x + 3, y + 7)
        pdf.set_font("Display", "", 15)
        color(INK)
        pdf.cell(tile_w - 6, 8, f'{mat["to_buy"]:,}' if isinstance(mat["to_buy"], int) else str(mat["to_buy"]))
        pdf.set_xy(x + 3, y + 15)
        pdf.set_font("Sans", "", 8.5)
        color(MUTED)
        detail = f'{r["exact"]} {mat["exact"]}' + (f' · {mat["detail"]}' if mat["detail"] else "")
        pdf.cell(tile_w - 6, 5, detail)
    pdf.set_y(y + 25)

    heading(r["defaults"])
    pdf.set_font("Sans", "", 9.5)
    color(MUTED)
    if rep["defaults"]:
        pdf.multi_cell(0, 5, r["defaults_lead"] + " " + " · ".join(f"{k}: {v}" for k, v in rep["defaults"]),
                       align="L", new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.cell(0, 5, r["no_defaults"], new_x="LMARGIN", new_y="NEXT")

    # The math behind every number.
    heading(r["math"])
    pdf.set_font("Sans", "", 9)
    color(MUTED)
    pdf.multi_cell(0, 4.5, r["math_lead"], align="L", new_x="LMARGIN", new_y="NEXT")
    for i, step in enumerate(rep["math"].steps, start=1):
        result = step["result"]
        pdf.ln(2)
        pdf.set_draw_color(*_rgb(BORDER))
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.l_margin + full, pdf.get_y())
        pdf.ln(1.5)
        pdf.set_font("Sans", "B", 11)
        color(INK)
        shown_result = f'{mathview.show_number(result.value, result.decimals)} {result.unit}'.strip()
        pdf.cell(0, 6, f'{i} · {step["title"]} — {shown_result}', new_x="LMARGIN", new_y="NEXT")
        for f in step["formulas"]:
            parts = f.parts(lang)
            pdf.set_font("Sans", "", 9.5)
            color(INK)
            pdf.multi_cell(0, 4.6, mathview.as_text(parts["formula"]), align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Sans", "", 9)
            color(MUTED)
            unit = f" {f.unit}" if f.unit else ""
            pdf.multi_cell(0, 4.6, mathview.as_text(parts["values"]) + unit, align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)

    def table(title: str, head: list[str], rows: list[list[str]], widths: list[float], numeric: set[int]):
        heading(title)
        scale = full / sum(widths)
        widths = [x * scale for x in widths]

        def head_row():
            pdf.set_font("Sans", "B", 8.5)
            color(INK)
            pdf.set_fill_color(*_rgb(BAND))
            pdf.set_draw_color(*_rgb(BORDER))
            for text, width in zip(head, widths, strict=True):
                pdf.cell(width, 6, text, border=1, fill=True)
            pdf.ln()
        head_row()
        pdf.set_font("Sans", "", 8.5)
        for row in rows:
            if pdf.get_y() + 5 > pdf.h - pdf.b_margin:
                pdf.add_page()
                head_row()
                pdf.set_font("Sans", "", 8.5)
            color(INK)
            for k, (text, width) in enumerate(zip(row, widths, strict=True)):
                text = str(text)
                while text and pdf.get_string_width(text) > width - 2:
                    text = text[:-2] + "…"
                pdf.cell(width, 5, text, border=1, align="R" if k in numeric else "L")
            pdf.ln()

    table(w["head_comparison"], head_columns(lang), head_rows(view, lang), [14, 30, 34, 30, 40, 30], {0, 1, 2, 3, 4, 5})
    table(r["details"], [w["section"], w["item"], w["per_piece"], w["per_order"], w["unit"]],
          table_rows(view, lang, units), [32, 92, 24, 24, 16], {2, 3})
    table(w["settings"], [w["setting"], w["value"], w["unit"], w["source"], w["flags"]],
          settings_rows(view, lang), [62, 20, 18, 22, 66], {1})
    table(w["warnings"], [w["row"], w["message"]], warning_rows(view, lang) or [[w["none"], ""]], [50, 138], set())
    return bytes(pdf.output())


def handoff(view: dict, purpose: str) -> dict:
    """The JSON hand-off file: quantities and minutes only, never a rate or a cost."""
    out = view["output"]
    inputs = view["inputs"]
    sources = {s["name"]: s["source"] for s in view["settings"]}
    bobbin_waste = next((s["value"] for s in view["settings"] if s["name"] == "bobbin_waste_percent"), None)
    materials = []
    for item in out["needle"]["items"]:
        materials.append({"item": f'Needle thread: {item["name"]} ({item["color"]})', "unit": "lb",
                          "quantity": item["per_order_lb"], "waste_percent": item["waste_percent"], "source": "derived"})
        materials.append({"item": f'Needle thread cones: {item["name"]} ({item["color"]})', "unit": "cones",
                          "quantity": item["cones_up"], "waste_percent": item["waste_percent"], "source": "derived"})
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
    work = [{"area": "Embroidery", "step": "Embroider", "resource": m["name"], "driver": "pieces",
             "count": inputs["quantity"], "minutes_per_unit": m["min_per_piece"], "minutes": m["min_per_order"],
             "source": "derived"}]
    flags = []
    costs = cost_settings()
    estimated = [s["name"] for s in view["settings"] if s["estimated"] and s["name"] not in costs]
    if estimated:
        flags.append("Estimated until verified: " + ", ".join(SETTINGS["en"].get(n, n) for n in estimated))
    if any(n not in costs for n in view["one_run_changes"]):
        flags.append("Changed for this run only: " + ", ".join(SETTINGS["en"].get(n, n) for n in view["one_run_changes"] if n not in costs))
    flags += [warning_text("en", x) for x in out["warnings"]]
    return {
        "format_version": FORMAT_VERSION,
        "conventions_version": CONVENTIONS_VERSION,
        "calculator": "embroidery-calculator",
        "app_version": __version__,
        "purpose": purpose,
        "created_at": datetime.fromisoformat(view["run_at"]).isoformat(timespec="seconds"),
        "settings_version": view["settings_version"],
        "order": {"name": view["name"], "quantity": inputs["quantity"], "unit": "pieces"},
        "work_lines": work,
        "material_lines": materials,
        "flags": flags,
    }


def json_bytes(body: dict) -> bytes:
    return json.dumps(body, indent=2, ensure_ascii=False).encode("utf-8")
