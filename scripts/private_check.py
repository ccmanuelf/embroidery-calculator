"""Private check: runs the owner's own cases, with his real values, through the calculator's engine.

The cases are not in this repository and never enter it. They are a JSON file kept outside it; give its path in
EMBROIDERY_PRIVATE_CASES. Run from the repository's top:

    EMBROIDERY_PRIVATE_CASES=/path/outside/the/repo/cases.json backend/.venv/bin/python scripts/private_check.py

The file holds {"cases": [case, ...]}. A case is:
    name      a label for the case
    inputs    the everyday inputs, as the Calculate screen sends them
    settings  optional: setting name -> value, over the seed defaults
    lists     optional: list name -> the whole list, in place of the seed list
    expect    [{"path": "needle.per_order_m", "value": 108000, "tol": 0.01}, ...]; tol is plus or minus, in the
              value's unit (0 when left out)
    source    optional: where the expected values come from

What it prints stays on this machine: never paste it into a commit, an issue or a pull request.
Exit code 0 when every expected value matches, 1 when one does not, 2 when the case file is missing or malformed.
"""

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import calc  # noqa: E402


def value_at(result: dict, path: str):
    node = result
    for part in path.split("."):
        if isinstance(node, list):
            node = node[int(part)]
        else:
            node = node[part]
    return node


def main() -> int:
    where = os.environ.get("EMBROIDERY_PRIVATE_CASES")
    if not where or not Path(where).is_file():
        print("Set EMBROIDERY_PRIVATE_CASES to the private case file (kept outside this repository).")
        return 2
    case_file = Path(where).resolve()
    if ROOT in case_file.parents:
        print("The private case file is inside the repository. Move it outside first.")
        return 2
    seed = json.loads((ROOT / "backend/app/seed/settings.json").read_text())
    cases = json.loads(case_file.read_text()).get("cases", [])
    if not cases:
        print("The private case file holds no cases.")
        return 2
    failed = 0
    checked = 0
    for case in cases:
        settings = {k: v["value"] for k, v in seed["settings"].items()}
        settings.update(case.get("settings", {}))
        lists = {k: list(v) for k, v in seed["lists"].items()}
        lists.update(case.get("lists", {}))
        try:
            result = calc.calculate(case["inputs"], settings, lists)
        except calc.InputError as error:
            print(f"FAIL {case['name']}: refused, {error.code} {error.field}")
            failed += 1
            continue
        before = failed
        for want in case["expect"]:
            checked += 1
            got = value_at(result, want["path"])
            tol = want.get("tol", 0)
            ok = got == want["value"] if isinstance(want["value"], str) else abs(got - want["value"]) <= tol
            if not ok:
                failed += 1
                print(f"FAIL {case['name']}: {want['path']} = {got}, expected {want['value']} (tolerance {tol})")
        print(f"{'ok  ' if failed == before else 'FAIL'} {case['name']}")
    print(f"{checked - failed} of {checked} expected values matched in {len(cases)} cases.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
