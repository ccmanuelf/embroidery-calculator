"""Checks on settings and lists before they are saved or used for one run."""

from __future__ import annotations

import math

from app.calc import MAX_HEADS, legal_weekly_hours
from app.defaults import default_values, seed_settings

SOURCE_TAGS = ("default", "entered", "table", "measured", "mapped", "derived", "estimated")


class RuleError(ValueError):
    def __init__(self, code: str, where: str, **params):
        self.code, self.where, self.params = code, where, params
        super().__init__(f"{code}: {where}")


SETTING_MAX = 1_000_000_000
# A ceiling on a machine's speed, above any embroidery machine's top speed, so a mistyped speed is refused by name.
MAX_SPEED_SPM = 2000


def check_value(name: str, meta: dict, value):
    kind = meta["kind"]
    if value is None or value == "":
        if meta.get("optional"):
            return None
        raise RuleError("required", name)
    if kind == "bool":
        if not isinstance(value, bool):
            raise RuleError("not_on_off", name)
        return value
    if kind == "choice":
        if value not in meta["choices"]:
            raise RuleError("not_a_choice", name, choices=meta["choices"])
        return value
    if isinstance(value, bool):
        raise RuleError("not_a_number", name)
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise RuleError("not_a_number", name) from None
    if not math.isfinite(number):
        raise RuleError("not_a_number", name)
    if meta.get("integer") and number != int(number):
        raise RuleError("whole_number", name)
    if "min" in meta and number < meta["min"]:
        raise RuleError("at_least", name, minimum=meta["min"])
    # No setting needs more; a bigger value only overflows the arithmetic.
    maximum = meta.get("max", SETTING_MAX)
    if number > maximum:
        raise RuleError("at_most", name, maximum=maximum)
    return int(number) if meta.get("integer") else number


def check_settings(values: dict, metas: dict) -> dict:
    """values: name -> value for every setting. Returns the cleaned values."""
    unknown = set(values) - set(metas)
    if unknown:
        raise RuleError("unknown_setting", sorted(unknown)[0])
    cleaned = {name: check_value(name, metas[name], values.get(name, metas[name]["value"])) for name in metas}
    hours = cleaned.get("machine_hours_per_week")
    legal = legal_weekly_hours(cleaned["plan_year"])
    if hours is not None and hours > legal:
        raise RuleError("hours_above_legal", "machine_hours_per_week", legal=legal, year=cleaned["plan_year"])
    # The picture estimate's range runs from each low density to its high one, and a line is narrower than a satin.
    for kind in ("fill", "satin", "line"):
        low, high = cleaned.get(f"picture_{kind}_low"), cleaned.get(f"picture_{kind}_high")
        if low is not None and high is not None and low > high:
            raise RuleError("low_above_high", f"picture_{kind}_high", low=low)
    line, satin = cleaned.get("picture_line_max_mm"), cleaned.get("picture_satin_max_mm")
    if line is not None and satin is not None and line >= satin:
        raise RuleError("line_not_narrower", "picture_satin_max_mm", line=line)
    # The two blends may not overlap: the line's band ends at or before the satin's begins.
    blend = cleaned.get("picture_blend_percent")
    if line is not None and satin is not None and blend is not None and line * (100 + blend) > satin * (100 - blend):
        raise RuleError("blend_bands_overlap", "picture_blend_percent", line=line, satin=satin)
    return cleaned


def _text(item: dict, key: str, where: str, max_len: int = 80) -> str:
    value = item.get(key)
    if not isinstance(value, str) or not value.strip():
        raise RuleError("required", where)
    if len(value) > max_len:
        raise RuleError("too_long", where, maximum=max_len)
    return value.strip()


def _number(item: dict, key: str, where: str, minimum: float, integer=False, maximum=None) -> float:
    value = item.get(key)
    if value is None or isinstance(value, bool):
        raise RuleError("required", where)
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise RuleError("not_a_number", where) from None
    if not math.isfinite(number):
        raise RuleError("not_a_number", where)
    if integer and number != int(number):
        raise RuleError("whole_number", where)
    if number < minimum:
        raise RuleError("at_least", where, minimum=minimum)
    maximum = SETTING_MAX if maximum is None else maximum
    if number > maximum:
        raise RuleError("at_most", where, maximum=maximum)
    return int(number) if integer else number


LIST_FIELDS = {
    "thread_items": {"text": ("id", "name", "type", "size", "color"), "number": (("tex", 0.1, False, None), ("waste_percent", 0, False, None),
                                                                          ("cone_length_m", 1, False, None))},
    "hoops": {"text": ("id", "name"), "number": (("length_in", 0.1, False, None), ("width_in", 0.1, False, None))},
    "machines": {"text": ("id", "name"), "number": (("heads", 1, True, MAX_HEADS),
                                                    ("speed_spm", 1, False, MAX_SPEED_SPM))},
    "bobbins": {"text": ("id", "name"), "number": (("length_m", 0.1, False, None),)},
}


def check_lists(lists: dict) -> dict:
    if set(lists) != set(LIST_FIELDS):
        raise RuleError("lists_incomplete", ",".join(sorted(set(LIST_FIELDS) ^ set(lists))))
    cleaned = {}
    for name, fields in LIST_FIELDS.items():
        items = lists[name]
        if not isinstance(items, list) or not items:
            raise RuleError("list_empty", name)
        if len(items) > 200:
            raise RuleError("too_many", name, maximum=200)
        seen = set()
        out = []
        for i, item in enumerate(items, start=1):
            if not isinstance(item, dict):
                raise RuleError("required", f"{name}.{i}")
            # A row's id is a code the page does not show, so a fault in it names the row by its name (sweep, Dec 23)
            called = item.get("name").strip() if isinstance(item.get("name"), str) else ""
            row_id = item.get("id")
            if not isinstance(row_id, str) or not row_id.strip():
                raise RuleError("missing_id", f"{name}.{i}", row=called)
            if len(row_id.strip()) > 80:
                raise RuleError("id_too_long", f"{name}.{i}", row=called, maximum=80)
            row = {k: _text(item, k, f"{name}.{i}.{k}") for k in fields["text"]}
            for key, minimum, integer, maximum in fields["number"]:
                row[key] = _number(item, key, f"{name}.{i}.{key}", minimum, integer, maximum)
            if row["id"] in seen:
                raise RuleError("duplicate_id", f"{name}.{i}", row=row["name"])
            seen.add(row["id"])
            out.append(row)
        cleaned[name] = out
    return cleaned


def differs_from_default(values: dict) -> list[str]:
    defaults = default_values()
    return sorted(n for n, v in values.items() if n in defaults and defaults[n] != v)


def default_metas() -> dict:
    return seed_settings()
