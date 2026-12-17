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

from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Font

from app import __version__
from app.defaults import cost_settings
from app.labels import SETTINGS, SOURCES, WORDS, warning_text

CONVENTIONS_VERSION = "1.1"
FORMAT_VERSION = 1
M_PER_YD = 0.9144
M_PER_IN = 0.0254


def _num(value: float, places: int) -> str:
    return f"{value:,.{places}f}"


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


def to_xlsx(view: dict, lang: str, units: str) -> bytes:
    w = WORDS[lang]
    wb = Workbook()
    ws = wb.active
    ws.title = w["result"][:31]
    for row in _header(view, lang):
        ws.append(_safe(row))
    ws.append([])
    ws.append([w["section"], w["item"], w["per_piece"], w["per_order"], w["unit"]])
    ws.cell(ws.max_row, 1).font = Font(bold=True)
    for row in table_rows(view, lang, units):
        ws.append(_safe(row))
    hc = wb.create_sheet(w["head_comparison"][:31])
    hc.append(head_columns(lang))
    hc.cell(1, 1).font = Font(bold=True)
    for row in head_rows(view, lang):
        hc.append(row)
    st = wb.create_sheet(w["settings"][:31])
    st.append([w["setting"], w["value"], w["unit"], w["source"], w["flags"]])
    for row in settings_rows(view, lang):
        st.append(_safe(row))
    wn = wb.create_sheet(w["warnings"][:31])
    wn.append([w["row"], w["message"]])
    for row in warning_rows(view, lang) or [[w["none"], ""]]:
        wn.append(_safe(row))
    for sheet in wb.worksheets:
        for col in sheet.columns:
            width = max(len(str(c.value or "")) for c in col)
            sheet.column_dimensions[col[0].column_letter].width = min(max(10, width + 2), 70)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _latin(text: str) -> str:
    """The PDF uses a core font, so characters outside Latin-1 are spelled out."""
    return (text.replace("²", "2").replace("’", "'").replace("–", "-").replace("—", "-")
            .encode("latin-1", "replace").decode("latin-1"))


def to_pdf(view: dict, lang: str, units: str) -> bytes:
    w = WORDS[lang]
    pdf = FPDF(orientation="L", format="Letter")
    pdf.set_auto_page_break(True, margin=12)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 8, _latin(w["title"]), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    for label, value in _header(view, lang):
        pdf.cell(0, 5, _latin(f"{label}: {value}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    def table(head: list[str], rows: list[list[str]], widths: list[int]):
        pdf.set_font("Helvetica", "B", 8)
        for text, width in zip(head, widths, strict=True):
            pdf.cell(width, 6, _latin(text), border=1)
        pdf.ln()
        pdf.set_font("Helvetica", "", 8)
        for row in rows:
            for text, width in zip(row, widths, strict=True):
                pdf.cell(width, 5, _latin(str(text))[: int(width / 1.6)], border=1)
            pdf.ln()
        pdf.ln(3)

    table([w["section"], w["item"], w["per_piece"], w["per_order"], w["unit"]],
          table_rows(view, lang, units), [45, 120, 35, 35, 20])
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 6, _latin(w["head_comparison"]), new_x="LMARGIN", new_y="NEXT")
    table(head_columns(lang), head_rows(view, lang), [20, 40, 50, 45, 60, 40])
    table([w["setting"], w["value"], w["unit"], w["source"], w["flags"]],
          settings_rows(view, lang), [75, 30, 20, 25, 105])
    table([w["row"], w["message"]], warning_rows(view, lang) or [[w["none"], ""]], [55, 200])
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
