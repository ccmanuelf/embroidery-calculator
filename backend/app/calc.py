"""The embroidery calculation engine (SPEC.md sections 3 and 5).

A pure function of the job inputs, the settings values and the lists: no
database, no web. Everything is computed in meters, grams and minutes with no
rounding inside a chain; only the screens and exports round what they show.
The shared thread math (unit conversions, weight from tex, waste once, cone
rounding) comes from app.threadmath, the marked copy.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date

from app import designfile, picture
from app import threadmath as tm

OZ_PER_SQ_YD_IN_G_PER_SQ_M = 33.906  # unit definition, SPEC 2.3
SQ_M_PER_SQ_IN = (tm.MM_PER_INCH / 1000) ** 2

# Mexico's legal weekly maximum hours by plan year: Ley Federal del Trabajo,
# art. 59 and the second transitional article of the reform published
# 2026-05-01 (https://www.diputados.gob.mx/LeyesBiblio/ref/lft/LFT_ref52_01may26.pdf,
# retrieved 2026-12-16). Each step starts on 1 January of its year.
LEGAL_WEEKLY_HOURS = {2026: 48, 2027: 46, 2028: 44, 2029: 42, 2030: 40}


def legal_weekly_hours(plan_year: int) -> float:
    if plan_year <= 2026:
        return 48
    if plan_year >= 2030:
        return 40
    return LEGAL_WEEKLY_HOURS[plan_year]


class InputError(ValueError):
    """A run that cannot go on. Names the field, never answers 0."""

    def __init__(self, code: str, field_name: str, **params):
        self.code = code
        self.field = field_name
        self.params = params
        super().__init__(f"{code}: {field_name}")


@dataclass
class Warning_:
    code: str
    row: str
    params: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {"code": self.code, "row": self.row, "params": self.params}


INPUT_MAX = 100_000_000
# Heads on one machine of the machine list, and the most rows the heads table can show (owner, Dec 17).
MAX_HEADS = 24
# Heads one operator tends, as the setting's own ceiling in the seed file.
MAX_HEADS_PER_OPERATOR = 100
# What the numbers are for, as the order names it (owner, Dec 22): the limits SPEC › Inputs and defaults proposes.
MAX_PRODUCT = 120
MAX_DESCRIPTION = 240
# How far ahead a due date can be, in days (ten years): past it a date is more likely a typing slip than a plan.
MAX_DUE_DAYS = 3660
# The logo inputs a design file can fill (SPEC, *Reading a DST file*), and the size it carries besides.
DESIGN_FILE_NUMBERS = ("stitches", "colors", "trims")
DESIGN_FILE_SIZES = ("width_mm", "height_mm")
# What a stitches-per-color row holds: its stitches and its thread item.
COLOR_ROW_KEYS = {"stitches", "thread_item_id"}
# Inputs that take a default when left empty (SPEC 2): everything but stitches, colors and quantity.
DEFAULTED_INPUTS = ("trims", "logos", "pieces_per_hoop", "layers", "hoop_id", "topping", "thread_item_id",
                    "machine_id", "bobbin_id", "compare_heads", "heads_per_operator")


def _require_int(inputs: dict, name: str, minimum: int, default=None) -> int:
    value = inputs.get(name, default)
    if value is None or value == "":
        raise InputError("required", name)
    if isinstance(value, bool):
        raise InputError("not_a_number", name)
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise InputError("not_a_number", name) from None
    if not math.isfinite(number) or number != int(number):
        raise InputError("whole_number", name)
    if number < minimum:
        raise InputError("at_least", name, minimum=minimum)
    if number > INPUT_MAX:
        raise InputError("at_most", name, maximum=INPUT_MAX)
    return int(number)


def _setting(settings: dict, name: str) -> float:
    value = settings.get(name)
    if value is None or isinstance(value, bool):
        raise InputError("setting_missing", name)
    return value


def _find(items: list, item_id, field_name: str) -> dict:
    for item in items:
        if item["id"] == item_id:
            return item
    raise InputError("not_on_list", field_name, value=str(item_id))


def _fits(cut_l: float, cut_w: float, l: float, w: float) -> bool:
    eps = 1e-9
    return (cut_l <= l + eps and cut_w <= w + eps) or (cut_l <= w + eps and cut_w <= l + eps)


def _material(kind: str, cut_l_in: float, cut_w_in: float, pieces_per_garment: float,
              quantity: int, settings: dict, prefix: str) -> dict:
    """Backing or topping: SPEC 3, stabilizer. All lengths in meters inside."""
    supply = settings[f"{prefix}_supply"]
    waste = _setting(settings, f"{prefix}_waste_percent")
    basis = settings.get(f"{prefix}_basis_weight")
    gsm = basis * OZ_PER_SQ_YD_IN_G_PER_SQ_M if basis else None
    cut_area_m2 = cut_l_in * cut_w_in * SQ_M_PER_SQ_IN
    pieces_order = pieces_per_garment * quantity
    out = {
        "kind": kind,
        "supply": supply,
        "cut_length_m": tm.meters_from_yards(cut_l_in / 36),
        "cut_width_m": tm.meters_from_yards(cut_w_in / 36),
        "cut_area_m2": cut_area_m2,
        "pieces_per_garment": pieces_per_garment,
        "waste_percent": waste,
    }
    if supply == "sheet":
        sl = _setting(settings, f"{prefix}_sheet_length_in")
        sw = _setting(settings, f"{prefix}_sheet_width_in")
        if not _fits(cut_l_in, cut_w_in, sl, sw):
            raise InputError("cut_bigger_than_sheet", f"{prefix}_sheet_length_in",
                             cut=f"{cut_l_in:g} x {cut_w_in:g}", sheet=f"{sl:g} x {sw:g}")
        sheets_exact = pieces_order * (1 + waste / 100)
        sheet_area = sl * sw * SQ_M_PER_SQ_IN
        out.update({
            "sheet_length_m": tm.meters_from_yards(sl / 36),
            "sheet_width_m": tm.meters_from_yards(sw / 36),
            "sheet_area_m2": sheet_area,
            "sheets_per_order_exact": sheets_exact,
            "sheets_per_order_up": tm.whole_up(sheets_exact),
            "area_used_per_order_m2": sheets_exact * sheet_area,
        })
        if gsm:
            out["grams_per_order"] = sheets_exact * sheet_area * gsm
    else:
        rw = _setting(settings, f"{prefix}_roll_width_in")
        rl_yd = _setting(settings, f"{prefix}_roll_length_yd")
        options = []
        for across_dim, along_dim in ((cut_w_in, cut_l_in), (cut_l_in, cut_w_in)):
            across = math.floor(rw / across_dim + 1e-9)
            if across >= 1:
                options.append((along_dim / across, across))
        if not options:
            raise InputError("cut_wider_than_roll", f"{prefix}_roll_width_in",
                             cut=f"{cut_l_in:g} x {cut_w_in:g}", roll=f"{rw:g}")
        length_in, across = min(options)
        length_per_piece_m = tm.meters_from_yards(length_in / 36)
        order_m = length_per_piece_m * pieces_order * (1 + waste / 100)
        roll_m = tm.meters_from_yards(rl_yd)
        rolls_exact = order_m / roll_m
        roll_area_piece = rw * length_in * SQ_M_PER_SQ_IN
        out.update({
            "roll_width_m": tm.meters_from_yards(rw / 36),
            "roll_length_m": roll_m,
            "across": across,
            "roll_length_per_piece_m": length_per_piece_m,
            "roll_area_per_piece_m2": roll_area_piece,
            "offcut_percent": (1 - cut_area_m2 / roll_area_piece) * 100,
            "roll_length_per_order_m": order_m,
            "rolls_exact": rolls_exact,
            "rolls_up": tm.whole_up(rolls_exact),
            "area_used_per_order_m2": order_m * tm.meters_from_yards(rw / 36),
        })
        if gsm:
            out["grams_per_order"] = out["area_used_per_order_m2"] * gsm
    return out


def _design_file(inputs: dict) -> dict | None:
    """What the page read from the logo's design file (app.designfile), kept with the result so the screen and every
    export can say which inputs came from it. Its shape and limits are checked here, the same limits the reader
    checks. No formula in this module reads it: its numbers are compared with the inputs the formulas use."""
    value = inputs.get("design_file")
    if value in (None, ""):
        return None
    if not isinstance(value, dict) or set(value) != {"name", "format", *DESIGN_FILE_NUMBERS, *DESIGN_FILE_SIZES,
                                                      "stitches_per_color"}:
        raise InputError("not_a_design_file", "design_file")
    name = value["name"]
    if not isinstance(name, str) or len(name) > designfile.NAME_MAX or value["format"] != "DST":
        raise InputError("not_a_design_file", "design_file")
    for key in DESIGN_FILE_NUMBERS:
        number = value[key]
        if isinstance(number, bool) or not isinstance(number, int) or not 0 <= number <= INPUT_MAX:
            raise InputError("not_a_design_file", "design_file")
    for key in DESIGN_FILE_SIZES:
        size = value[key]
        if isinstance(size, bool) or not isinstance(size, (int, float)) or not math.isfinite(size) \
                or not 0 <= size <= designfile.MAX_MM:
            raise InputError("not_a_design_file", "design_file")
    per_color = value["stitches_per_color"]
    if not isinstance(per_color, list) or len(per_color) > designfile.MAX_COLORS or not all(
            isinstance(n, int) and not isinstance(n, bool) and 0 < n <= INPUT_MAX for n in per_color):
        raise InputError("not_a_design_file", "design_file")
    return {"name": designfile.clean_name(name), "format": "DST", **{k: value[k] for k in DESIGN_FILE_NUMBERS},
            **{k: float(value[k]) for k in DESIGN_FILE_SIZES}, "stitches_per_color": list(per_color)}


def _picture(inputs: dict, settings: dict, design: dict | None) -> dict | None:
    """The logo's picture, as the page sends it back (app.picture), with the stitch range for its size worked out
    with this run's settings. Like the design file, no other formula reads it: its estimate is compared with the
    stitch count and colors the formulas use. A job has one logo source, a design file or a picture."""
    value = inputs.get("picture")
    if value in (None, ""):
        return None
    if design is not None:
        raise InputError("one_logo_source", "picture")
    try:
        checked = picture.check_picture(value)
        return {**checked, "estimate": picture.estimate(checked, settings)}
    except picture.PictureError as err:
        raise InputError(err.code, "picture", **err.params) from None


def _about(inputs: dict, name: str, limit: int) -> str:
    """The product or style the order is for, or a line describing it: optional text, trimmed, carried into the
    result and every report as typed so a reader who did not fill the form knows the product. No formula reads it."""
    value = inputs.get(name)
    if value is None:
        return ""
    # One line of text: a line break or another control character would break the PDF footer and the sheet headings.
    if not isinstance(value, str) or any(ord(ch) < 32 or ord(ch) == 127 for ch in value.strip()):
        raise InputError("bad_request", name)
    value = value.strip()
    if len(value) > limit:
        raise InputError("too_long", name, maximum=limit)
    return value


def _due_date(inputs: dict, today: date) -> date | None:
    """The order's due date, an ISO date (YYYY-MM-DD), or None when it is left empty. It must fall after today,
    since the days left before it are what the order can use."""
    value = inputs.get("due_date")
    if value in (None, ""):
        return None
    if not isinstance(value, str):
        raise InputError("not_a_date", "due_date")
    try:
        due = date.fromisoformat(value.strip())
    except ValueError:
        raise InputError("not_a_date", "due_date") from None
    if due <= today:
        raise InputError("due_after_today", "due_date", today=today.isoformat())
    if (due - today).days > MAX_DUE_DAYS:
        raise InputError("due_too_far", "due_date", maximum=MAX_DUE_DAYS)
    return due


def rate_block(machine: dict, capacity: dict, operator: dict | None, shift_hours: float | None) -> dict:
    """Pieces per hour, then per shift, per head, per operator and for the whole job (owner, Dec 20).

    One head makes a piece every head minutes per piece: the machine's minutes per piece times its heads, in both
    modes (with the operator model on, minutes per piece is the head pace divided by the heads). The whole job is the
    machine with all its heads; an operator's rate exists only with the operator model on. With no shift length
    (a result saved before the setting existed) the shift length and every per-shift figure are None: not recorded.
    """
    head_min = machine["min_per_piece"] * machine["heads"]
    head_hour = 60 / head_min
    op_hour = operator["pieces_per_operator_hour"] if operator else None
    job_hour = capacity["pieces_per_machine_hour"]
    shift = shift_hours or None
    return {
        "shift_hours": shift,
        "head_min_per_piece": head_min,
        "per_head_hour": head_hour,
        "per_head_shift": head_hour * shift if shift else None,
        "per_operator_hour": op_hour,
        "per_operator_shift": op_hour * shift if operator and shift else None,
        "per_job_hour": job_hour,
        "per_job_shift": job_hour * shift if shift else None,
        "shifts_for_order": machine["hours_per_order"] / shift if shift else None,
    }


def with_face(output: dict, settings: dict) -> dict:
    """A result saved before the rate block existed gets it from its own stored numbers, at the shift length its
    settings carry. One saved before the shift length existed (Dec 20) recorded none: its shift length and per-shift
    figures are None, and the page and every export say "not recorded" in their place (owner, D6, Dec 23). Nothing
    stored changes."""
    if "rate" in output:
        return output
    return {**output, "rate": rate_block(output["machine"], output["capacity"], output.get("operator"),
                                         settings.get("shift_hours")),
            "due": output.get("due")}


def calculate(inputs: dict, settings: dict, lists: dict, today: date | None = None) -> dict:
    """Run one job. inputs: everyday values; settings: name -> value; lists: the four lists; today: the day the run
    counts a due date from (the computer's own date when not given)."""
    today = today or date.today()
    stitches = _require_int(inputs, "stitches", 1)
    colors = _require_int(inputs, "colors", 1)
    quantity = _require_int(inputs, "quantity", 1)
    due = _due_date(inputs, today)
    product = _about(inputs, "product", MAX_PRODUCT)
    description = _about(inputs, "description", MAX_DESCRIPTION)
    trims = _require_int(inputs, "trims", 0, default=0)
    logos = _require_int(inputs, "logos", 1, default=1)
    per_hoop = _require_int(inputs, "pieces_per_hoop", 1, default=1)
    layers = _require_int(inputs, "layers", 1, default=1)
    hoops = lists["hoops"]
    if not hoops:
        raise InputError("list_empty", "hoop_id")
    hoop = _find(hoops, inputs.get("hoop_id") or hoops[0]["id"], "hoop_id")
    threads = lists["thread_items"]
    if not threads:
        raise InputError("list_empty", "thread_item_id")
    thread_item = _find(threads, inputs.get("thread_item_id") or threads[0]["id"], "thread_item_id")
    machines = lists["machines"]
    if not machines:
        raise InputError("list_empty", "machine_id")
    machine = _find(machines, inputs.get("machine_id") or machines[0]["id"], "machine_id")
    bobbins = lists["bobbins"]
    if not bobbins:
        raise InputError("list_empty", "bobbin_id")
    bobbin = _find(bobbins, inputs.get("bobbin_id") or bobbins[0]["id"], "bobbin_id")
    topping_on = bool(inputs.get("topping", False))
    # How far the heads table goes is the person's pick; left empty, it stops at the picked machine's own heads.
    if inputs.get("compare_heads") in (None, ""):
        compare_heads = machine["heads"]
    else:
        compare_heads = _require_int(inputs, "compare_heads", 1)
        if compare_heads > MAX_HEADS:
            raise InputError("at_most", "compare_heads", maximum=MAX_HEADS)

    # The operator model (owner, Dec 20): an operator tends a number of heads and spends handling minutes on each
    # piece; a head makes a piece no faster than the machine sews it or the operator serves it, whichever is slower.
    operator_on = bool(settings.get("operator_model_on"))
    if operator_on:
        if inputs.get("heads_per_operator") in (None, ""):
            per_operator = _setting(settings, "heads_per_operator")
        else:
            per_operator = _require_int(inputs, "heads_per_operator", 1)
            # the same ceiling as the setting it stands in for
            if per_operator > MAX_HEADS_PER_OPERATOR:
                raise InputError("at_most", "heads_per_operator", maximum=MAX_HEADS_PER_OPERATOR)
        handling = _setting(settings, "handling_min_per_piece")
    else:
        per_operator = None
        handling = None

    # The few values only the person knows are required; every other input falls back to a default, and the result
    # names the ones that did, so a default is never mistaken for a typed value.
    defaults_used = [name for name in DEFAULTED_INPUTS if inputs.get(name) in (None, "")
                     and (operator_on or name != "heads_per_operator")]
    # An input still holding the number the design file gave is from the file; one changed after the read is typed.
    design = _design_file(inputs)
    logo = (("stitches", stitches), ("colors", colors), ("trims", trims))
    from_file = [name for name, used in logo if design is not None and name not in defaults_used
                 and used == design[name]]
    typed_over_file = [name for name, used in logo if design is not None and name not in defaults_used
                       and used != design[name]]
    # The same for a picture: the stitch count against the middle of its range, the colors against its regions.
    pic = _picture(inputs, settings, design)
    guess = {"stitches": pic["estimate"]["middle"], "colors": pic["estimate"]["colors"]} if pic else {}
    from_picture = [name for name, used in logo[:2] if pic is not None and used == guess[name]]
    typed_over_picture = [name for name, used in logo[:2] if pic is not None and used != guess[name]]

    warnings: list[Warning_] = []

    needle_mm = _setting(settings, "needle_mm_per_stitch")
    bobbin_mm = _setting(settings, "bobbin_mm_per_stitch")
    bobbin_tex = _setting(settings, "bobbin_tex")
    bobbin_waste = _setting(settings, "bobbin_waste_percent")
    if bobbin_waste < 5 or bobbin_waste > 30:
        warnings.append(Warning_("waste_outside", "bobbin_waste_percent", {"value": bobbin_waste}))

    # Needle thread (SPEC 3): stitches x logos x mm / 1,000 x (1 + waste of that thread item)
    def needle_m(st: float, item: dict) -> float:
        return tm.with_waste(st * logos * needle_mm / 1000, item["waste_percent"])

    per_color = inputs.get("stitches_per_color") or []
    rows = []
    if per_color:
        total = 0
        for i, row in enumerate(per_color, start=1):
            # A row holds its stitches and its thread item, nothing else, so nothing extra is kept with the run.
            extra = sorted(set(row) - COLOR_ROW_KEYS)
            if extra:
                raise InputError("unknown_input", f"stitches_per_color.{i}.{extra[0]}")
            row_stitches = _require_int(row, "stitches", 1)
            item = _find(threads, row.get("thread_item_id") or threads[0]["id"], f"stitches_per_color.{i}.thread_item_id")
            total += row_stitches
            rows.append((item, row_stitches))
        if len(per_color) != colors:
            warnings.append(Warning_("color_rows_differ", "stitches_per_color",
                                     {"rows": len(per_color), "colors": colors}))
        if total != stitches:
            warnings.append(Warning_("color_stitches_differ", "stitches_per_color",
                                     {"total": total, "stitches": stitches}))
    else:
        rows.append((thread_item, stitches))

    by_item: dict[str, dict] = {}
    for item, row_stitches in rows:
        entry = by_item.setdefault(item["id"], {"item": item, "stitches": 0, "rows": 0})
        entry["stitches"] += row_stitches
        entry["rows"] += 1
    if per_color and any(e["rows"] > 1 for e in by_item.values()):
        warnings.append(Warning_("color_item_repeated", "stitches_per_color"))

    items_out = []
    for entry in by_item.values():
        item = entry["item"]
        if item["waste_percent"] < 5 or item["waste_percent"] > 30:
            warnings.append(Warning_("item_waste_outside", f'thread_items.{item["id"]}.waste_percent',
                                     {"value": item["waste_percent"], "item": item["name"]}))
        piece_m = needle_m(entry["stitches"], item)
        order_m = piece_m * quantity
        exact, up = tm.cones(order_m, item["cone_length_m"])
        g_piece = tm.grams_from_meters(piece_m, item["tex"])
        items_out.append({
            "thread_item_id": item["id"],
            "name": item["name"],
            "color": item.get("color", ""),
            "tex": item["tex"],
            "waste_percent": item["waste_percent"],
            "cone_length_m": item["cone_length_m"],
            "stitches": entry["stitches"],
            "per_piece_m": piece_m,
            "per_order_m": order_m,
            "per_piece_g": g_piece,
            "per_order_g": g_piece * quantity,
            "per_piece_lb": tm.pounds_from_grams(g_piece),
            "per_order_lb": tm.pounds_from_grams(g_piece * quantity),
            "cones_per_piece": piece_m / item["cone_length_m"],
            "cones_exact": exact,
            "cones_up": up,
        })

    needle_piece_m = sum(i["per_piece_m"] for i in items_out)
    needle_order_m = needle_piece_m * quantity
    needle_piece_g = sum(i["per_piece_g"] for i in items_out)
    # Each item has its own cone length, so cones add up per item.
    cones_exact = sum(i["cones_exact"] for i in items_out)
    if per_color:
        cones_up = sum(i["cones_up"] for i in items_out)
    else:
        cones_up = tm.whole_up(cones_exact)
    needle = {
        "per_piece_m": needle_piece_m,
        "per_order_m": needle_order_m,
        "per_piece_g": needle_piece_g,
        "per_order_g": needle_piece_g * quantity,
        "per_piece_lb": tm.pounds_from_grams(needle_piece_g),
        "per_order_lb": tm.pounds_from_grams(needle_piece_g * quantity),
        "cones_per_piece": sum(i["cones_per_piece"] for i in items_out),
        "cones_exact": cones_exact,
        "cones_up": cones_up,
        "counted_per_color": bool(per_color),
        "cones_at_least_by_colors": max(cones_up, colors),
        # What to buy: whole cones per item when colors have their own rows; with none, at least one cone per color,
        # since each color needs its own cone (owner, Jan 1, "One cone per color").
        "cones_to_buy": cones_up if per_color else max(cones_up, colors),
        "items": items_out,
    }

    # Bobbin thread (SPEC 3)
    bobbin_piece_m = tm.with_waste(stitches * logos * bobbin_mm / 1000, bobbin_waste)
    bobbin_piece_g = tm.grams_from_meters(bobbin_piece_m, bobbin_tex)
    each_piece = bobbin_piece_m / bobbin["length_m"]
    bobbin_out = {
        "bobbin_id": bobbin["id"],
        "name": bobbin["name"],
        "length_m": bobbin["length_m"],
        "tex": bobbin_tex,
        "bom_unit": settings.get("bobbin_bom_unit", "lb"),
        "per_piece_m": bobbin_piece_m,
        "per_order_m": bobbin_piece_m * quantity,
        "per_piece_g": bobbin_piece_g,
        "per_order_g": bobbin_piece_g * quantity,
        "per_piece_lb": tm.pounds_from_grams(bobbin_piece_g),
        "per_order_lb": tm.pounds_from_grams(bobbin_piece_g * quantity),
        "per_piece_each": each_piece,
        "per_order_each_exact": each_piece * quantity,
        "per_order_each_up": tm.whole_up(each_piece * quantity),
    }

    # Stabilizer and topping (SPEC 3)
    margin = _setting(settings, "cut_margin_in")
    cut_l = hoop["length_in"] + 2 * margin
    cut_w = hoop["width_in"] + 2 * margin
    layers_used = layers
    two_layer_applied = False
    if settings.get("two_layer_rule") and stitches > _setting(settings, "two_layer_threshold") and layers < 2:
        layers_used = 2
        two_layer_applied = True
        warnings.append(Warning_("two_layer_rule_applied", "layers",
                                 {"threshold": settings["two_layer_threshold"]}))
    if layers > 3:
        warnings.append(Warning_("layers_outside", "layers", {"value": layers}))
    backing = _material("backing", cut_l, cut_w, layers_used * logos / per_hoop, quantity, settings, "stabilizer")
    backing["layers"] = layers_used
    backing["two_layer_rule_applied"] = two_layer_applied
    topping = None
    if topping_on:
        topping = _material("topping", cut_l, cut_w, logos / per_hoop, quantity, settings, "topping")
        topping["layers"] = 1

    # Machine run time (SPEC 3), seconds inside the cycle, minutes out
    speed = machine["speed_spm"]
    heads = machine["heads"]
    t_cc = _setting(settings, "color_change_s")
    t_trim = _setting(settings, "trim_s")
    t_hoop = _setting(settings, "hoop_change_s")
    # Where the garment is hooped (a proposal, changeable): a multi-head machine sews while spare frames are hooped
    # off the machine, so it stops only for the frame change, the hoop change setting. A single head hooped on the
    # machine stands still while its piece is handled, so with the operator model on, hooping lives in the handling
    # time alone and the hoop change leaves the cycle (owner, Dec 20: no double counting).
    hooped_on_machine = operator_on and heads == 1 and settings.get("single_head_hooping") == "machine"
    color_changes = colors - 1
    # One cycle is one hoop: it sews every logo it holds, so stitches and trims count once per piece in the hoop,
    # while a ganged design changes color once for all of them and the hoop changes once (audit Jan 1, owner "Act").
    cycle_stitches = stitches * per_hoop
    events_s = color_changes * t_cc + trims * per_hoop * t_trim + (0 if hooped_on_machine else t_hoop)
    optional = []
    # A bobbin is changed when it runs out: the stitches one bobbin lasts, never a separate setting (owner, D3).
    bobbin_life = bobbin["length_m"] / tm.with_waste(bobbin_mm / 1000, bobbin_waste)
    # A person who knows how long their bobbins last can type it; time then uses the typed value, marked as typed
    # (settled list 12).
    if inputs.get("bobbin_stitches") in (None, ""):
        bobbin_typed = None
        bobbin_used = bobbin_life
    else:
        bobbin_typed = _require_int(inputs, "bobbin_stitches", 1)
        bobbin_used = bobbin_typed
    # Breaks and bobbin changes count on every head (owner, Jan 1, "Every head, off"): a break on any head stops the
    # machine, and every head's bobbin runs out in the same cycle.
    if settings.get("bobbin_change_on"):
        n = cycle_stitches / bobbin_used * heads
        optional.append({"event": "bobbin_change", "per_cycle": n, "seconds": n * _setting(settings, "bobbin_change_s")})
    if settings.get("thread_break_on"):
        n = cycle_stitches * heads / _setting(settings, "thread_break_every_st")
        optional.append({"event": "thread_break", "per_cycle": n, "seconds": n * _setting(settings, "thread_break_s")})
    if settings.get("cone_change_on"):
        # One cycle sews the hoop's logos on every head; each thread item empties its cones at its own waste and cone
        # length.
        n = sum(tm.with_waste(e["stitches"] * needle_mm / 1000, e["item"]["waste_percent"]) / e["item"]["cone_length_m"]
                for e in by_item.values()) * per_hoop * heads
        optional.append({"event": "cone_change", "per_cycle": n, "seconds": n * _setting(settings, "cone_change_s")})
    optional_s = sum(e["seconds"] for e in optional)
    # The machine averages less than its set speed (starts, slow stitches, short stops): one named setting, applied
    # once to the sewing (owner, Jan 1, 75%).
    running_pct = _setting(settings, "running_speed_percent")
    running_speed = speed * running_pct / 100
    sew_min = cycle_stitches / running_speed
    cycle_min = sew_min + (events_s + optional_s) / 60
    if operator_on:
        # Minutes one head spends per piece, seen from each side; the slower side sets the pace.
        head_machine = cycle_min * logos / per_hoop + (handling if hooped_on_machine else 0)
        head_operator = handling * per_operator
        head_pace = max(head_machine, head_operator)
        min_per_piece = head_pace / heads
    else:
        head_pace = cycle_min * logos / per_hoop
        min_per_piece = cycle_min * logos / (heads * per_hoop)
    # Setup (design load, threading, first sew-out) once per order, not per piece (owner, Jan 1, 15 min).
    setup_min = _setting(settings, "setup_min_per_order")
    run_min = min_per_piece * quantity
    order_min = run_min + setup_min
    machine_out = {
        "machine_id": machine["id"],
        "name": machine["name"],
        "heads": heads,
        "speed_spm": speed,
        "running_speed_percent": running_pct,
        "running_speed_spm": running_speed,
        "cycle_stitches": cycle_stitches,
        "color_changes": color_changes,
        "sew_min": sew_min,
        "events_min": events_s / 60,
        "optional_events": optional,
        "optional_min": optional_s / 60,
        "cycle_min": cycle_min,
        "cycles_per_order": quantity * logos / (heads * per_hoop),
        "min_per_piece": min_per_piece,
        "run_min_per_order": run_min,
        "setup_min": setup_min,
        "min_per_order": order_min,
        "hours_per_order": order_min / 60,
    }

    plan_year = int(_setting(settings, "plan_year"))
    legal = legal_weekly_hours(plan_year)
    entered = settings.get("machine_hours_per_week")
    if entered is not None and entered > legal:
        raise InputError("hours_above_legal", "machine_hours_per_week", legal=legal, year=plan_year)
    hours_week = entered if entered is not None else legal
    per_hour = 60 / min_per_piece
    capacity = {
        "pieces_per_machine_hour": per_hour,
        "machine_hours_per_week": hours_week,
        "hours_source": "entered" if entered is not None else "legal_max",
        "legal_max_hours": legal,
        "plan_year": plan_year,
        "pieces_per_week": per_hour * hours_week,
        "weeks_for_order": order_min / 60 / hours_week,
    }

    operator = None
    if operator_on:
        operators = heads / per_operator
        operator = {
            "handling_min": handling,
            # How long a head stands sewn and waiting for its operator on each piece; 0 when the machine sets the pace.
            "head_wait_min": head_pace - head_machine,
            "heads_per_operator": per_operator,
            "hooping": "machine" if hooped_on_machine else "frames",
            "head_min_machine": head_machine,
            "head_min_operator": head_operator,
            "head_min_per_piece": head_pace,
            "limited_by": "operator" if head_operator >= head_machine else "machine",
            "operators_exact": operators,
            "people_needed": tm.whole_up(operators),
            "pieces_per_operator_hour": 60 / head_pace * per_operator,
            "pieces_per_operator_week": 60 / head_pace * per_operator * hours_week,
            "operator_min_per_piece": head_pace / per_operator,
            "operator_hours_per_order": order_min / 60 * operators,
        }

    # Head comparison (SPEC 4): the same cycle, at the picked machine's speed, on 1 to compare_heads heads
    head_comparison = []
    for n_heads in range(1, compare_heads + 1):
        # With the operator model on, each head keeps the same pace, the picked machine's hooping included (the table
        # compares heads of that machine's kind); more heads need more operators.
        per_piece = head_pace / n_heads if operator_on else cycle_min * logos / (n_heads * per_hoop)
        head_comparison.append({
            "heads": n_heads,
            "min_per_piece": per_piece,
            "pieces_per_machine_hour": 60 / per_piece,
            "pieces_per_week": 60 / per_piece * hours_week,
            "hours_per_order": (per_piece * quantity + setup_min) / 60,
            "weeks_for_order": (per_piece * quantity + setup_min) / 60 / hours_week,
            "operators": n_heads / per_operator if operator_on else None,
        })

    rate = rate_block(machine_out, capacity, operator, _setting(settings, "shift_hours"))

    # The due date (owner, Dec 20, "One and two"): the weeks left to it, at the machine hours a week capacity already
    # uses, say whether the order fits; and at this machine's pace per head, how many heads, and with the operator
    # model on how many people, would finish it by then. Heads may be more than one machine has: they are heads of
    # this machine's kind, on as many machines as it takes.
    due_out = None
    if due is not None:
        days = (due - today).days
        hours_available = days / 7 * hours_week
        # The setup takes its minutes out of the time to the date before the pieces share what is left.
        run_available_min = hours_available * 60 - setup_min
        if run_available_min <= 0:
            raise InputError("setup_over_due", "due_date", setup=setup_min, hours=round(hours_available, 2))
        heads_exact = head_pace * quantity / run_available_min
        heads_due = tm.whole_up(heads_exact)
        due_out = {
            "due_date": due.isoformat(),
            "from_date": today.isoformat(),
            "days_left": days,
            "weeks_left": days / 7,
            "hours_available": hours_available,
            "hours_spare": hours_available - machine_out["hours_per_order"],
            "fits": machine_out["hours_per_order"] <= hours_available,
            "heads_needed_exact": heads_exact,
            "heads_needed": heads_due,
            "operators_needed_exact": heads_due / per_operator if operator_on else None,
            "people_needed": tm.whole_up(heads_due / per_operator) if operator_on else None,
        }

    # Cost: needle thread only (SPEC 4), PowerUser and Admin see it
    price = _setting(settings, "cone_price")
    cost = {
        "thread_per_piece": needle["cones_per_piece"] * price,
        "thread_per_order_exact": cones_exact * price,
        "thread_per_order_up": needle["cones_to_buy"] * price,
    }

    # Cross-check between settings (SPEC 4)
    cross_check = {
        "bobbin_lasts_stitches": bobbin_life,
        "bobbin_change_every_st": bobbin_used,
        "bobbin_change_source": "typed" if bobbin_typed is not None else "calculated",
    }

    return {
        "inputs_used": {
            "product": product, "description": description,
            "stitches": stitches, "colors": colors, "trims": trims, "logos": logos,
            "pieces_per_hoop": per_hoop, "quantity": quantity, "layers": layers,
            "hoop_id": hoop["id"], "thread_item_id": thread_item["id"], "machine_id": machine["id"],
            "bobbin_id": bobbin["id"], "topping": topping_on, "compare_heads": compare_heads,
            "bobbin_stitches": bobbin_typed, "heads_per_operator": per_operator,
            "due_date": due.isoformat() if due else None, "design_file": design,
            "picture": {k: v for k, v in pic.items() if k != "estimate"} if pic else None,
            "stitches_per_color": [{"stitches": s, "thread_item_id": it["id"]} for it, s in rows] if per_color else [],
        },
        "defaults_used": defaults_used,
        "from_file": from_file,
        "typed_over_file": typed_over_file,
        "picture": pic["estimate"] if pic else None,
        "from_picture": from_picture,
        "typed_over_picture": typed_over_picture,
        "needle": needle,
        "bobbin": bobbin_out,
        "backing": backing,
        "topping": topping,
        "machine": machine_out,
        "capacity": capacity,
        "operator": operator,
        "rate": rate,
        "due": due_out,
        "head_comparison": head_comparison,
        "cost": cost,
        "cross_check": cross_check,
        "warnings": [w.as_dict() for w in warnings],
    }


COST_KEYS = ("cost",)
