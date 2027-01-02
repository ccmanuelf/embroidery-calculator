"""The operator model (owner, Dec 20): a head makes a piece no faster than the machine sews it or the operator serves
it, whichever is slower, and the result says how many people the machine needs.

The known answers below are worked by hand from the seed defaults: 2.5 min of handling per piece (an estimate each
shop replaces with its own timing) and 4 heads per operator. A small logo on a single head hooped on the machine:
2,000 stitches, 3 colors, 800 spm set, which the 75% average running speed makes 600 (owner, Jan 1); 15 min setup
per order.
"""

import pytest

from app import calc
from app.defaults import default_values, seed_lists

SMALL_LOGO = {"stitches": 2000, "colors": 3, "quantity": 1000, "machine_id": "machine-1"}
SHIFT_MIN = 8 * 60


def run(inputs=None, lists=None, **settings):
    values = default_values()
    values.update(settings)
    return calc.calculate({**SMALL_LOGO, **(inputs or {})}, values, lists or seed_lists())


def per_shift(head_min_per_piece: float) -> float:
    return SHIFT_MIN / head_min_per_piece


def test_four_heads_per_operator_make_48_a_head_and_192_an_operator_in_an_8_h_shift():
    out = run()
    m, op = out["machine"], out["operator"]
    # hooped on the machine: no 12 s hoop change; cycle = 2,000 / 600 + (2 x 7) / 60 = 3.3333 + 0.2333 = 3.5667 min
    assert m["cycle_min"] == pytest.approx(2000 / 600 + 14 / 60, abs=1e-9)
    # machine side = 3.5667 + 2.5 handling (the head stands still while it is handled) = 6.0667 min
    assert op["head_min_machine"] == pytest.approx(2000 / 600 + 14 / 60 + 2.5, abs=1e-9)
    # operator side = 2.5 x 4 heads = 10 min: the operator sets the pace
    assert op["head_min_operator"] == pytest.approx(10, abs=1e-9)
    assert op["limited_by"] == "operator"
    assert m["min_per_piece"] == pytest.approx(10, abs=1e-9)
    # 480 / 10 = 48 pieces a head; x 4 heads = 192 pieces an operator
    assert per_shift(op["head_min_per_piece"]) == pytest.approx(48, abs=1e-9)
    assert op["pieces_per_operator_hour"] * 8 == pytest.approx(192, abs=1e-9)
    # one single head takes a quarter of one operator; whole people: 1
    assert op["operators_exact"] == pytest.approx(0.25) and op["people_needed"] == 1
    # while the operator is the limit, the operators' time is the handling: 2.5 min a piece, 2,500 min for 1,000
    # pieces, and a quarter of the 15 min setup the operator tends on this head: 2,503.75 min
    assert op["operator_min_per_piece"] == pytest.approx(2.5, abs=1e-9)
    assert op["operator_hours_per_order"] * 60 == pytest.approx(2500 + 15 / 4, abs=1e-6)
    # capacity follows: 6 pieces a machine hour, 276 a week at the 46 h of plan year 2027
    assert out["capacity"]["pieces_per_machine_hour"] == pytest.approx(6, abs=1e-9)
    assert out["capacity"]["pieces_per_week"] == pytest.approx(276, abs=1e-9)


@pytest.mark.parametrize("speed", [450, 650])
def test_a_slower_head_gives_the_same_output_while_the_operator_is_the_limit(speed):
    lists = seed_lists()
    lists["machines"][0]["speed_spm"] = speed
    out = run(lists=lists)
    op = out["operator"]
    # set at 450 spm, 337.5 average: 5.926 + 0.233 + 2.5 = 8.66 min; at 650, 487.5: 4.103 + 0.233 + 2.5 = 6.84 min;
    # both under the operator's 10 (owner, Dec 20; the guide's Operators and people: slowed heads cost no output
    # while the operator is the limit)
    assert op["head_min_machine"] == pytest.approx(2000 / (speed * 0.75) + 14 / 60 + 2.5, abs=1e-9)
    assert op["limited_by"] == "operator"
    assert per_shift(op["head_min_per_piece"]) == pytest.approx(48, abs=1e-9)
    assert op["pieces_per_operator_hour"] * 8 == pytest.approx(192, abs=1e-9)


def test_six_heads_per_operator_keep_the_operators_192_and_spread_it_thinner():
    op = run({"heads_per_operator": "6"})["operator"]
    # 2.5 x 6 = 15 min a head: 480 / 15 = 32 pieces a head, x 6 = 192 an operator, the same total
    assert op["head_min_per_piece"] == pytest.approx(15, abs=1e-9)
    assert per_shift(op["head_min_per_piece"]) == pytest.approx(32, abs=1e-9)
    assert op["pieces_per_operator_hour"] * 8 == pytest.approx(192, abs=1e-9)
    assert op["heads_per_operator"] == 6


def test_the_machine_sets_the_pace_when_it_is_slower_than_the_operator():
    # The worked example on a 6-head machine, hooped on spare frames: 17.833 min a cycle against the operator's 10
    out = calc.calculate({"stitches": 10000, "colors": 5, "trims": 6, "quantity": 1500, "machine_id": "machine-2"},
                         default_values(), seed_lists())
    op = out["operator"]
    assert op["hooping"] == "frames" and op["limited_by"] == "machine"
    # the frame change stays in the cycle, so the known answers hold: 17.833 / 6 = 2.972 min per piece
    assert out["machine"]["cycle_min"] == pytest.approx(17.8333333, abs=1e-6)
    assert out["machine"]["min_per_piece"] == pytest.approx(2.972, abs=5e-4)
    # 6 heads / 4 per operator = 1.5 operators; whole people: 2
    assert op["operators_exact"] == pytest.approx(1.5) and op["people_needed"] == 2


def test_hooping_on_frames_keeps_the_hoop_change_and_overlaps_handling_with_sewing():
    out = run(single_head_hooping="frames")
    op = out["operator"]
    # cycle = 3.3333 + (2 x 7 + 12) / 60 = 3.7667 min, and handling no longer stops the head
    assert out["machine"]["cycle_min"] == pytest.approx(2000 / 600 + 26 / 60, abs=1e-9)
    assert op["head_min_machine"] == pytest.approx(2000 / 600 + 26 / 60, abs=1e-9)
    assert op["hooping"] == "frames"


def test_the_operator_model_off_is_the_machine_alone():
    out = run(operator_model_on=False)
    assert out["operator"] is None
    # cycle = 3.3333 + (2 x 7 + 12) / 60 = 3.7667 min on one head
    assert out["machine"]["min_per_piece"] == pytest.approx(2000 / 600 + 26 / 60, abs=1e-9)
    assert all(row["operators"] is None for row in out["head_comparison"])


def test_each_row_of_the_heads_table_keeps_the_head_pace_and_counts_its_operators():
    rows = run({"compare_heads": "6"})["head_comparison"]
    assert [row["min_per_piece"] for row in rows] == pytest.approx([10 / n for n in range(1, 7)])
    assert [row["operators"] for row in rows] == pytest.approx([n / 4 for n in range(1, 7)])


def test_heads_per_operator_must_be_a_whole_number_of_one_or_more():
    for bad, code in (("0", "at_least"), ("2.5", "whole_number"), ("101", "at_most")):
        with pytest.raises(calc.InputError) as err:
            run({"heads_per_operator": bad})
        assert err.value.code == code and err.value.field == "heads_per_operator"
