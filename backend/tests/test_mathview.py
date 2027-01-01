"""The math behind every number: each formula, worked at full precision, is the number the calculation produced; it
shows at the decimals the answer and the tables use, and its numbers line, worked by hand, lands on the number it shows
(visual standard rule 16; one rounding rule and one set of decimals per figure, Dec 23)."""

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
    # The sweep's case (Dec 22): the math once showed 181.1 pieces a week against the answer's 181.0
    "math against the answer": ({"stitches": 16095, "colors": 10, "trims": 17, "quantity": 4274,
                                 "machine_id": "machine-3", "pieces_per_hoop": 3}, {}),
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
            # The result is the calculation's own figure, and the formula worked at full precision gives it too
            assert f.value == f.exact, f"{case}: {f.label}"
            assert abs(f.computed - f.exact) <= 1e-9 * max(1, abs(f.exact)), f"{case}: {f.label} = {f.computed}, calculated {f.exact}"
            # Worked by hand from the numbers its line writes, it lands on the number it shows
            written = mathview.as_text(f.parts("en")["values"]).rsplit(" = ", 1)
            by_hand = mathview.evaluate(mathview._as_written(f.term, f.extra))
            assert mathview.show_number(by_hand, f.decimals) == written[1], f"{case}: {f.label}"
            checked += 1
    assert checked >= 25


@pytest.mark.parametrize("case", list(CASES))
def test_the_shown_results_match_the_tables_at_their_decimals(case):
    """The page's tables and the math show the same figures, at the same decimals, rounded by one rule (half up on the
    number as written): the math ends on the number the answer shows."""
    from app import exports
    v = view_for(*CASES[case])
    out = v["output"]
    by_code = {f.code: f for s in mathview.build(v, "en", "metric").steps for f in s["formulas"]}

    def math(code):
        f = by_code[code]
        return mathview.show_number(f.value, f.decimals)

    def table(value, places):
        return exports._num(value, places).replace(",", "")

    assert math("pieces_week") == table(out["capacity"]["pieces_per_week"], 1).removesuffix(".0")
    assert by_code["pieces_week"].decimals == 1 and by_code["pieces_hour"].decimals == 1
    assert by_code["min_piece"].decimals == 3 and by_code["min_order"].decimals == 1
    assert by_code["hours_order"].decimals == 2 and by_code["cycle_min"].decimals == 2
    assert by_code["head_pieces_hour"].decimals == 1 and by_code["weeks_order"].decimals == 2
    assert by_code["cones_up"].value == out["needle"]["cones_up"]
    assert by_code["bobbins_up"].value == out["bobbin"]["per_order_each_up"]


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


def test_the_xlsx_stored_values_round_by_the_one_rule():
    # The value a recalculated sheet's ROUND shows is the value read to 15 significant digits, rounded half up: the
    # same rule as the page and the PDF, with no nudge that rounds a number just under a half up.
    from app import exports
    assert exports._xl_round(0.1249999999995, 2) == mathview.rounded(0.1249999999995, 2) == 0.12
    assert exports._xl_round(-0.1249999999995, 2) == -0.12
    assert exports._xl_round(22.985, 2) == 22.99 and exports._xl_round(55 / 8, 2) == 6.88


def test_the_grams_lines_divide_by_metres_per_kilometre():
    # Tex is grams per 1,000 m, so metres × tex ÷ 1,000 gives grams; the 1,000 is metres per kilometre, not mm per m
    # (the Jan 1 audit).
    for lang, name in (("en", "(m per km; tex is g per km))"), ("es", "(m por km; el tex es g por km))")):
        b = mathview.build(view_for({}, {}), lang, "us")
        for code in ("needle_g_order", "bobbin_g_order"):
            f = next(f for s in b.steps for f in s["formulas"] if f.code == code)
            assert mathview.as_text(f.parts(lang)["formula"]).endswith(name), (lang, code)
