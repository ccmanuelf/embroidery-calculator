"""The math behind every number: each formula, worked from the numbers as they are shown, lands on the number the
calculation produced, at the decimals it is shown with (visual standard rule 16)."""

from datetime import date, timedelta

import pytest

from app import calc, mathview
from app.defaults import default_values, seed_lists

EXAMPLE = {"stitches": 10000, "colors": 5, "trims": 6, "logos": 1, "pieces_per_hoop": 1, "quantity": 1500,
           "hoop_id": "hoop-1", "layers": 1, "machine_id": "machine-2", "bobbin_id": "L"}
PER_COLOR = [{"stitches": 4000, "thread_item_id": "thread-1"}, {"stitches": 3000, "thread_item_id": "thread-2"},
             {"stitches": 2000, "thread_item_id": "thread-3"}, {"stitches": 600, "thread_item_id": "thread-4"},
             {"stitches": 400, "thread_item_id": "thread-5"}]

def SOON(days):  # noqa: N802  a due date that many days after the day the tests run
    return (date.today() + timedelta(days=days)).isoformat()


CASES = {
    "worked example": ({}, {}),
    "per color": ({"stitches_per_color": PER_COLOR}, {}),
    "per color, one row": ({"colors": 1, "stitches_per_color": [{"stitches": 10000, "thread_item_id": "thread-2"}]}, {}),
    "two logos, three per hoop, topping": ({"logos": 2, "pieces_per_hoop": 3, "topping": True, "layers": 2}, {}),
    "roll supply": ({}, {"stabilizer_supply": "roll", "topping_supply": "roll"}),
    "roll with topping": ({"topping": True}, {"stabilizer_supply": "roll", "topping_supply": "roll"}),
    "basis weight": ({"topping": True}, {"stabilizer_basis_weight": 1.5, "topping_basis_weight": 0.8}),
    "every optional event": ({}, {"bobbin_change_on": True, "thread_break_on": True, "cone_change_on": True}),
    "typed bobbin life": ({"bobbin_stitches": 25000}, {"bobbin_change_on": True}),
    "optional events, per color": ({"stitches_per_color": PER_COLOR},
                                   {"bobbin_change_on": True, "cone_change_on": True}),
    "two-layer rule": ({"stitches": 12000}, {"two_layer_rule": True}),
    "odd numbers": ({"stitches": 7341, "colors": 3, "trims": 11, "quantity": 2099, "machine_id": "machine-3"},
                    {"needle_mm_per_stitch": 5.5, "bobbin_waste_percent": 17, "machine_hours_per_week": 40}),
    "big order": ({"stitches": 41103, "quantity": 250000}, {}),
    "small order": ({"stitches": 1, "colors": 1, "quantity": 1}, {}),
    "heads compared to 24": ({"compare_heads": 24}, {}),
    "due date that fits": ({"due_date": SOON(60)}, {}),
    "due date short": ({"due_date": SOON(3), "quantity": 25000}, {}),
    "operator model off, due date": ({"due_date": SOON(5), "quantity": 9000}, {"operator_model_on": False}),
    "single head, six per operator, 10 h shift": ({"machine_id": "machine-1", "heads_per_operator": 6, "stitches": 2000,
                                                  "colors": 3, "due_date": SOON(10)}, {"shift_hours": 10}),
}


def view_for(inputs, settings, shows_costs=True):
    values = default_values()
    values.update(settings)
    lists = seed_lists()
    out = calc.calculate({**EXAMPLE, **inputs}, values, lists)
    if not shows_costs:
        out = {k: v for k, v in out.items() if k not in calc.COST_KEYS}
    return {"output": out, "settings_values": values, "lists": lists, "shows_costs": shows_costs}


@pytest.mark.parametrize("units", ["us", "metric"])
@pytest.mark.parametrize("case", list(CASES))
def test_every_formula_lands_on_the_calculated_number(case, units):
    b = mathview.build(view_for(*CASES[case]), "en", units)
    checked = 0
    for step in b.steps:
        for f in step["formulas"]:
            # The chain uses shown numbers, so the last shown digit may differ from the exact figure by one.
            unit = 10.0 ** -(f.decimals if f.decimals is not None else 9)
            assert abs(f.value - f.exact) <= unit + 1e-9 * abs(f.exact), f"{case}: {f.label} = {f.value}, calculated {f.exact}"
            checked += 1
    assert checked >= 25


@pytest.mark.parametrize("case", list(CASES))
def test_the_shown_results_match_the_tables_at_their_decimals(case):
    """The page's tables round the exact numbers; the math view rounds its chain. Both show the same figures."""
    v = view_for(*CASES[case])
    out = v["output"]
    by_code = {f.code: f.value for s in mathview.build(v, "en", "metric").steps for f in s["formulas"]}
    assert round(by_code["pieces_week"], 1) == round(out["capacity"]["pieces_per_week"], 1)
    assert round(by_code["min_piece"], 3) == round(out["machine"]["min_per_piece"], 3)
    assert round(by_code["min_order"], 1) == round(out["machine"]["min_per_order"], 1)
    assert round(by_code["hours_order"], 2) == round(out["machine"]["hours_per_order"], 2)
    assert round(by_code["cycle_min"], 3) == round(out["machine"]["cycle_min"], 3)
    assert by_code["cones_up"] == out["needle"]["cones_up"]
    assert by_code["bobbins_up"] == out["bobbin"]["per_order_each_up"]


def test_every_group_and_name_sits_in_parentheses():
    b = mathview.build(view_for({}, {}), "en", "us")
    piece = next(f for s in b.steps for f in s["formulas"] if f.code == "needle_m_piece")
    p = piece.parts("en")
    assert mathview.as_text(p["formula"]) == (
        "Needle thread per piece (m) = ((((Stitches per logo) × (Logos per piece) × (Needle thread per stitch (mm)))"
        " ÷ (mm per m)) × ((One) + ((Thread waste (%)) ÷ (Percent))))")
    assert mathview.as_text(p["values"]) == "= ((((10000) × (1) × (6)) ÷ (1000)) × ((1) + ((20) ÷ (100)))) = 72"


def test_the_spanish_names_are_spanish():
    steps = mathview.steps(view_for({}, {}), "es", "metric")
    assert steps[0]["title"] == "Hilo de aguja"
    assert mathview.as_text(steps[0]["formulas"][0]["formula"]).startswith("Hilo de aguja por pieza (m) = ")


def test_cost_formulas_only_where_the_view_carries_costs():
    assert "cost" in [s["key"] for s in mathview.steps(view_for({}, {}), "en", "us")]
    hidden = mathview.steps(view_for({}, {}, shows_costs=False), "en", "us")
    assert "cost" not in [s["key"] for s in hidden]
    text = " ".join(mathview.as_text(f["formula"]) for s in hidden for f in s["formulas"])
    assert "price" not in text.lower() and "cost" not in text.lower()


def test_every_name_has_both_languages():
    for key, (en, es) in mathview.N.items():
        assert en and es, key
