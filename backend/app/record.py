"""A result saved by an older version, read for today's screens and exports without a figure made up.

A saved result is never changed (app.db). An older one may lack a key a later version added. Where the result itself
recorded the value under an older name, it is read from there; anything else stays missing, and the screens and
exports say "not recorded" in its place or leave its part out with that line. Nothing here works out a figure; the
one figure worked out on open is the per-shift rate of a result saved before the shift length existed (calc.with_face),
which the screens and exports say assumes an 8 h shift.
"""

from __future__ import annotations

import copy

# Settings a version before Dec 17 kept for every thread item and the bobbin alike; each run recorded the value it used.
SHARED_WASTE, SHARED_CONE = "thread_waste_percent", "cone_length_m"


def with_record(output: dict, values: dict) -> tuple[dict, dict]:
    """The output and the settings values a result recorded, with the values it recorded under an older name read
    into today's places: before Dec 17 one thread waste served every thread item and the bobbin, and one cone length
    every item."""
    if SHARED_WASTE not in values and SHARED_CONE not in values:
        return output, values
    output, values = copy.deepcopy(output), dict(values)
    for item in output.get("needle", {}).get("items", []):
        if "waste_percent" not in item and SHARED_WASTE in values:
            item["waste_percent"] = values[SHARED_WASTE]
        if "cone_length_m" not in item and SHARED_CONE in values:
            item["cone_length_m"] = values[SHARED_CONE]
    if "bobbin_waste_percent" not in values and SHARED_WASTE in values:
        values["bobbin_waste_percent"] = values[SHARED_WASTE]
    return output, values
