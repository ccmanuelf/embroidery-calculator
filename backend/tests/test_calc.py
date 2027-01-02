"""Known-answer tests for the engine: SPEC.md section 4, the worked example.

Each test shows its arithmetic. Tolerances are half a unit of the last digit
the spec shows, because the spec rounds only what it shows.
"""

import pytest

from app import calc
from app.defaults import default_values, seed_lists

EXAMPLE = {
    "stitches": 10000, "colors": 5, "trims": 6, "logos": 1, "pieces_per_hoop": 1,
    "quantity": 1500, "hoop_id": "hoop-1", "layers": 1, "machine_id": "machine-2",
    "bobbin_id": "L",
}


def run(inputs=None, **settings):
    values = default_values()
    values.update(settings)
    return calc.calculate({**EXAMPLE, **(inputs or {})}, values, seed_lists())


def yd(m):
    return m / 0.9144


def test_needle_thread_per_piece_72_m_78_74_yd_1_944_g_0_004286_lb():
    # 10,000 x 0.006 x 1.2 = 72 m; 72 / 0.9144 = 78.74 yd; 72 x 27 / 1,000 = 1.944 g; / 453.59237 = 0.004286 lb
    n = run()["needle"]
    assert n["per_piece_m"] == pytest.approx(72, abs=1e-9)
    assert yd(n["per_piece_m"]) == pytest.approx(78.74, abs=5e-3)
    assert n["per_piece_g"] == pytest.approx(1.944, abs=5e-4)
    assert n["per_piece_lb"] == pytest.approx(0.004286, abs=5e-7)


def test_needle_thread_per_order_108_000_m_118_110_24_yd_2_916_g_6_4287_lb():
    # 72 x 1,500 = 108,000 m = 118,110.24 yd; 1.944 x 1,500 = 2,916 g; / 453.59237 = 6.4287 lb
    n = run()["needle"]
    assert n["per_order_m"] == pytest.approx(108000, abs=1e-6)
    assert yd(n["per_order_m"]) == pytest.approx(118110.24, abs=5e-3)
    assert n["per_order_g"] == pytest.approx(2916, abs=5e-4)
    assert n["per_order_lb"] == pytest.approx(6.4287, abs=5e-5)


def test_cones_0_0144_per_piece_21_6_exact_22_up_at_least_5_per_color():
    # 72 / 5,000 = 0.0144; 108,000 / 5,000 = 21.6 -> 22; 5 colors -> at least 5
    n = run()["needle"]
    assert n["cones_per_piece"] == pytest.approx(0.0144, abs=5e-5)
    assert n["cones_exact"] == pytest.approx(21.6, abs=1e-9)
    assert n["cones_up"] == 22
    assert n["cones_at_least_by_colors"] == 22
    assert yd(n["items"][0]["cone_length_m"]) == pytest.approx(5468.07, abs=5e-3)


def test_thread_cost_0_144_per_piece_216_exact_220_on_22_cones():
    # 72 / 5,000 x 10 = 0.144; 21.6 x 10 = 216.00; 22 x 10 = 220.00
    c = run()["cost"]
    assert c["thread_per_piece"] == pytest.approx(0.144, abs=5e-4)
    assert c["thread_per_order_exact"] == pytest.approx(216.00, abs=5e-3)
    assert c["thread_per_order_up"] == pytest.approx(220.00, abs=5e-3)


def test_bobbin_thread_36_m_39_37_yd_0_972_g_0_002143_lb_and_per_order():
    # 10,000 x 0.003 x 1.2 = 36 m = 39.37 yd; 36 x 27 / 1,000 = 0.972 g = 0.002143 lb
    # x 1,500: 54,000 m = 59,055.12 yd; 1,458 g; 3.2143 lb
    b = run()["bobbin"]
    assert b["per_piece_m"] == pytest.approx(36, abs=1e-9)
    assert yd(b["per_piece_m"]) == pytest.approx(39.37, abs=5e-3)
    assert b["per_piece_g"] == pytest.approx(0.972, abs=5e-4)
    assert b["per_piece_lb"] == pytest.approx(0.002143, abs=5e-7)
    assert b["per_order_m"] == pytest.approx(54000, abs=1e-6)
    assert yd(b["per_order_m"]) == pytest.approx(59055.12, abs=5e-3)
    assert b["per_order_g"] == pytest.approx(1458, abs=5e-4)
    assert b["per_order_lb"] == pytest.approx(3.2143, abs=5e-5)


def test_bobbins_each_type_l_0_30_and_450_type_m_0_18_and_270():
    # 36 / 120 = 0.30, x 1,500 = 450; 36 / 200 = 0.18, x 1,500 = 270
    l = run()["bobbin"]
    assert l["per_piece_each"] == pytest.approx(0.30, abs=5e-3)
    assert l["per_order_each_exact"] == pytest.approx(450, abs=1e-9)
    assert l["per_order_each_up"] == 450
    assert yd(l["length_m"]) == pytest.approx(131.23, abs=5e-3)
    m = run({"bobbin_id": "M"})["bobbin"]
    assert m["per_piece_each"] == pytest.approx(0.18, abs=5e-3)
    assert m["per_order_each_up"] == 270
    assert yd(m["length_m"]) == pytest.approx(218.72, abs=5e-3)


def test_stabilizer_cut_7_5_by_7_5_in_56_25_sq_in_0_0363_sq_m():
    # 5.5 + 2 x 1 = 7.5 in each way; 7.5 x 7.5 = 56.25 in2 = 56.25 x 0.00064516 = 0.0363 m2
    s = run()["backing"]
    assert s["cut_length_m"] / 0.0254 == pytest.approx(7.5, abs=1e-9)
    assert s["cut_width_m"] / 0.0254 == pytest.approx(7.5, abs=1e-9)
    assert s["cut_area_m2"] / 0.0254 ** 2 == pytest.approx(56.25, abs=1e-9)
    assert s["cut_area_m2"] == pytest.approx(0.0363, abs=5e-5)


def test_pre_cut_sheets_1_575():
    # 1 sheet per piece, 7.5 x 7.5 fits 10 x 12; 1,500 x 1.05 = 1,575
    s = run()["backing"]
    assert s["supply"] == "sheet"
    assert s["pieces_per_garment"] == 1
    assert s["sheets_per_order_exact"] == pytest.approx(1575, abs=1e-9)
    assert s["sheets_per_order_up"] == 1575


def test_roll_2_across_3_75_in_per_piece_156_25_yd_164_06_yd_1_64_rolls_2_up():
    # 20 / 7.5 = 2 across; 7.5 / 2 = 3.75 in; 3.75 x 20 = 75 in2 used, 1 - 56.25/75 = 25% offcut
    # 3.75 x 1,500 / 36 = 156.25 yd; x 1.05 = 164.06 yd; / 100 = 1.64 rolls -> 2
    s = run(stabilizer_supply="roll")["backing"]
    assert s["across"] == 2
    assert s["roll_length_per_piece_m"] / 0.0254 == pytest.approx(3.75, abs=1e-9)
    assert s["roll_area_per_piece_m2"] / 0.0254 ** 2 == pytest.approx(75, abs=1e-9)
    assert s["offcut_percent"] == pytest.approx(25, abs=1e-9)
    assert yd(s["roll_length_per_order_m"]) == pytest.approx(164.06, abs=5e-3)
    assert yd(s["roll_length_per_order_m"]) / 1.05 == pytest.approx(156.25, abs=1e-9)
    assert s["rolls_exact"] == pytest.approx(1.64, abs=5e-3)
    assert s["rolls_up"] == 2


def test_machine_time_cycle_17_833_min_2_972_per_piece_4_473_min_74_56_h():
    # 800 x 75 / 100 = 600 average spm; 10,000 / 600 + (4 x 7 + 6 x 5 + 12) / 60 = 16.667 + 1.167 = 17.833 min;
    # / 6 heads = 2.972 min; 250 cycles x 17.833 = 4,458.3 min, + 15 min setup = 4,473.3 min = 74.56 machine hours
    m = run()["machine"]
    assert m["color_changes"] == 4
    assert m["running_speed_spm"] == pytest.approx(600, abs=1e-9)
    assert m["cycle_min"] == pytest.approx(17.833, abs=5e-4)
    assert m["min_per_piece"] == pytest.approx(2.972, abs=5e-4)
    assert m["cycles_per_order"] == pytest.approx(250, abs=1e-9)
    assert m["run_min_per_order"] == pytest.approx(4458.3, abs=0.05)
    assert m["setup_min"] == 15
    assert m["min_per_order"] == pytest.approx(4473.3, abs=0.05)
    assert m["hours_per_order"] == pytest.approx(74.56, abs=5e-3)


def test_at_full_set_speed_and_no_setup_the_cycle_is_the_set_speeds():
    # The two named settings at 100% and 0 min give the set-speed figures: 13.667 min, 2.278 a piece, 3,417 min
    m = run(running_speed_percent=100, setup_min_per_order=0)["machine"]
    assert m["cycle_min"] == pytest.approx(13.667, abs=5e-4)
    assert m["min_per_piece"] == pytest.approx(2.278, abs=5e-4)
    assert m["min_per_order"] == pytest.approx(3417, abs=0.5)


def test_the_average_running_speed_slows_only_the_sewing_once():
    # At 50%, sewing doubles (10,000 / 400 = 25 min) and the stops stay 70 s: 25 + 1.167 = 26.167 min
    m = run(running_speed_percent=50, setup_min_per_order=0)["machine"]
    assert m["sew_min"] == pytest.approx(25, abs=1e-9)
    assert m["events_min"] == pytest.approx(70 / 60, abs=1e-9)
    assert m["cycle_min"] == pytest.approx(25 + 70 / 60, abs=1e-9)


def test_setup_is_added_once_per_order_not_per_piece():
    # 30 min setup: one piece and 1,500 pieces both get 30 min more than with none
    for qty in (1, 1500):
        with_setup = run({"quantity": qty}, setup_min_per_order=30)["machine"]["min_per_order"]
        without = run({"quantity": qty}, setup_min_per_order=0)["machine"]["min_per_order"]
        assert with_setup - without == pytest.approx(30, abs=1e-9)


def test_capacity_20_2_pieces_per_machine_hour_and_per_week_at_the_legal_max():
    # 60 / 2.9722 = 20.19 pieces per machine hour; plan year 2027 -> 46 h; 20.19 x 46 = 928.6
    c = run()["capacity"]
    assert c["pieces_per_machine_hour"] == pytest.approx(20.2, abs=0.05)
    assert c["machine_hours_per_week"] == 46
    assert c["hours_source"] == "legal_max"
    assert c["pieces_per_week"] == pytest.approx(60 / (17.8333333 / 6) * 46, abs=1e-3)
    assert c["pieces_per_week"] == pytest.approx(928.6, abs=0.05)


def test_a_power_user_can_lower_machine_hours_but_not_above_the_legal_max():
    assert run(machine_hours_per_week=40)["capacity"]["machine_hours_per_week"] == 40
    with pytest.raises(calc.InputError) as err:
        run(machine_hours_per_week=50)
    assert err.value.code == "hours_above_legal"


@pytest.mark.parametrize("year,hours", [(2026, 48), (2027, 46), (2028, 44), (2029, 42), (2030, 40), (2035, 40)])
def test_legal_weekly_hours_follow_the_2026_reform(year, hours):
    assert calc.legal_weekly_hours(year) == hours


def test_bobbin_cross_check_an_l_bobbin_lasts_33_333_stitches():
    # 120 / (0.003 x 1.2) = 33,333 stitches, and bobbin changes are counted at that same interval (owner, D3)
    x = run()["cross_check"]
    assert x["bobbin_lasts_stitches"] == pytest.approx(33333, abs=0.5)
    assert x["bobbin_change_every_st"] == x["bobbin_lasts_stitches"]


def test_bobbin_changes_follow_the_bobbin_length_and_its_waste():
    # M bobbin: 200 / (0.003 x 1.2) = 55,556 stitches; bobbin waste 10%: 120 / (0.003 x 1.1) = 36,364 stitches
    m = run({"bobbin_id": "M"}, bobbin_change_on=True)
    assert m["cross_check"]["bobbin_change_every_st"] == pytest.approx(55556, abs=0.5)
    # every head's bobbin runs out in the same cycle: 6 heads
    assert m["machine"]["optional_events"][0]["per_cycle"] == pytest.approx(10000 / (200 / 0.0036) * 6, abs=1e-9)
    w = run(bobbin_change_on=True, bobbin_waste_percent=10)
    assert w["cross_check"]["bobbin_change_every_st"] == pytest.approx(36364, abs=0.5)
    assert w["machine"]["optional_events"][0]["per_cycle"] == pytest.approx(10000 / (120 / 0.0033) * 6, abs=1e-9)


def test_a_typed_bobbin_life_drives_bobbin_changes_and_is_marked_typed():
    # Settled list 12: time uses the calculated bobbin life unless a person types their own, marked as typed
    t = run({"bobbin_stitches": 25000}, bobbin_change_on=True)
    x = t["cross_check"]
    assert x["bobbin_change_every_st"] == 25000
    assert x["bobbin_change_source"] == "typed"
    assert x["bobbin_lasts_stitches"] == pytest.approx(33333, abs=0.5)
    assert t["machine"]["optional_events"][0]["per_cycle"] == pytest.approx(10000 / 25000 * 6, abs=1e-12)
    assert t["inputs_used"]["bobbin_stitches"] == 25000
    assert run()["cross_check"]["bobbin_change_source"] == "calculated"
    with pytest.raises(calc.InputError) as err:
        run({"bobbin_stitches": 0})
    assert err.value.field == "bobbin_stitches"


@pytest.mark.parametrize("missing", ["stitches", "colors", "quantity"])
def test_a_missing_required_input_stops_with_its_name_never_0(missing):
    with pytest.raises(calc.InputError) as err:
        run({missing: None})
    assert err.value.field == missing
    assert err.value.code == "required"


def test_only_stitches_colors_and_quantity_are_needed_and_the_result_names_every_default():
    # Minimal inputs (owner, Dec 17): the rest fall back to defaults, and the result says which ones did
    out = calc.calculate({"stitches": 10000, "colors": 5, "quantity": 1500}, default_values(), seed_lists())
    assert out["inputs_used"]["hoop_id"] == "hoop-1" and out["inputs_used"]["machine_id"] == "machine-1"
    assert out["defaults_used"] == list(calc.DEFAULTED_INPUTS)
    typed = run()
    assert set(typed["defaults_used"]) == {"topping", "thread_item_id", "compare_heads", "heads_per_operator"}
    # with the operator model off, heads per operator is not used, so it is not named as a default
    off = run(operator_model_on=False)
    assert set(off["defaults_used"]) == {"topping", "thread_item_id", "compare_heads"}


def test_a_cut_bigger_than_the_sheet_stops_with_a_message():
    with pytest.raises(calc.InputError) as err:
        run(stabilizer_sheet_length_in=6, stabilizer_sheet_width_in=6)
    assert err.value.code == "cut_bigger_than_sheet"


def test_cones_per_color_give_each_color_at_least_one_cone():
    rows = [{"stitches": 6000, "thread_item_id": "thread-1"}] + [
        {"stitches": 1000, "thread_item_id": f"thread-{i}"} for i in range(2, 6)]
    n = run({"stitches_per_color": rows})["needle"]
    # 6,000 x 0.0072 x 1,500 = 64,800 m -> 12.96 -> 13; 1,000 x 0.0072 x 1,500 = 10,800 m -> 2.16 -> 3, four times
    assert [i["cones_up"] for i in n["items"]] == [13, 3, 3, 3, 3]
    assert n["cones_up"] == 25
    assert n["counted_per_color"] is True
    assert n["per_order_m"] == pytest.approx(108000, abs=1e-6)


def test_with_no_per_color_rows_the_cones_to_buy_and_their_cost_are_at_least_one_per_color():
    # Audit Jan 1 (owner, "One cone per color"): 5,000 x 0.0072 x 10 = 360 m = 0.072 cones by length -> 1, but
    # 5 colors each need a cone: 5 to buy, 5 x 10.00 = 50.00 on cones to buy
    out = run({"stitches": 5000, "colors": 5, "quantity": 10})
    n = out["needle"]
    assert n["cones_up"] == 1
    assert n["cones_to_buy"] == 5
    assert out["cost"]["thread_per_order_up"] == pytest.approx(50.00, abs=5e-3)
    # by length wins when it is more: the worked example's 22 cones against 5 colors
    assert run()["needle"]["cones_to_buy"] == 22
    # with per-color rows, the rows' own whole cones are bought
    rows = [{"stitches": 1000, "thread_item_id": f"thread-{i}"} for i in range(1, 6)]
    per = run({"stitches": 5000, "colors": 5, "quantity": 10, "stitches_per_color": rows})
    assert per["needle"]["cones_to_buy"] == per["needle"]["cones_up"] == 5


def test_per_color_rows_that_do_not_add_up_are_warned_by_row():
    rows = [{"stitches": 4000, "thread_item_id": "thread-1"}]
    w = run({"stitches_per_color": rows})["warnings"]
    codes = {x["code"] for x in w}
    assert {"color_rows_differ", "color_stitches_differ"} <= codes
    assert all(x["row"] == "stitches_per_color" for x in w if x["code"].startswith("color_"))


def lists_with(**item_changes):
    """The seed lists with each named thread item changed: lists_with(**{"thread-2": {"waste_percent": 10}})."""
    lists = seed_lists()
    for item in lists["thread_items"]:
        item.update(item_changes.get(item["id"], {}))
    return lists


def run_lists(lists, inputs=None, **settings):
    values = default_values()
    values.update(settings)
    return calc.calculate({**EXAMPLE, **(inputs or {})}, values, lists)


def test_waste_outside_5_to_30_percent_is_warned():
    assert any(w["code"] == "waste_outside" for w in run(bobbin_waste_percent=35)["warnings"])
    w = run_lists(lists_with(**{"thread-1": {"waste_percent": 35}}))["warnings"]
    assert [x["row"] for x in w if x["code"] == "item_waste_outside"] == ["thread_items.thread-1.waste_percent"]
    assert not run()["warnings"]


def test_each_thread_item_uses_its_own_waste_and_cone_length():
    # Color 1: 6,000 st x 0.006 x 1.20 = 43.2 m; x 1,500 = 64,800 m / 5,000 = 12.96 cones -> 13
    # Color 2: 4,000 st x 0.006 x 1.10 = 26.4 m; x 1,500 = 39,600 m / 2,000 = 19.8 cones -> 20
    lists = lists_with(**{"thread-2": {"waste_percent": 10, "cone_length_m": 2000}})
    rows = [{"stitches": 6000, "thread_item_id": "thread-1"}, {"stitches": 4000, "thread_item_id": "thread-2"}]
    n = run_lists(lists, {"colors": 2, "stitches_per_color": rows})["needle"]
    one, two = n["items"]
    assert one["per_piece_m"] == pytest.approx(43.2) and two["per_piece_m"] == pytest.approx(26.4)
    assert (one["cones_exact"], one["cones_up"]) == (pytest.approx(12.96), 13)
    assert (two["cones_exact"], two["cones_up"]) == (pytest.approx(19.8), 20)
    assert n["cones_exact"] == pytest.approx(32.76) and n["cones_up"] == 33
    # cones per piece: 43.2 / 5,000 + 26.4 / 2,000 = 0.00864 + 0.0132 = 0.02184
    assert n["cones_per_piece"] == pytest.approx(0.02184)


def test_bobbin_waste_is_its_own_setting_and_item_waste_leaves_the_bobbin_alone():
    # 10,000 x 0.003 x 1.20 = 36 m whatever the thread items say
    lists = lists_with(**{"thread-1": {"waste_percent": 10}})
    assert run_lists(lists)["bobbin"]["per_piece_m"] == pytest.approx(36)
    assert run(bobbin_waste_percent=10)["bobbin"]["per_piece_m"] == pytest.approx(33)
    assert run(bobbin_waste_percent=10)["needle"]["per_piece_m"] == pytest.approx(72)


def test_thread_cost_follows_each_items_cone_length():
    # one item, 2,500 m cones: 72 / 2,500 x 10 = 0.288 per piece; 108,000 / 2,500 = 43.2 cones -> 44, x 10
    c = run_lists(lists_with(**{"thread-1": {"cone_length_m": 2500}}))["cost"]
    assert c["thread_per_piece"] == pytest.approx(0.288)
    assert c["thread_per_order_exact"] == pytest.approx(432)
    assert c["thread_per_order_up"] == pytest.approx(440)


def test_heads_compared_stop_at_the_machines_own_heads_by_default():
    # Owner, Dec 17: the table goes as far as the person picks; left empty, to the picked machine's heads (6 here)
    out = run()
    assert [r["heads"] for r in out["head_comparison"]] == list(range(1, 7))
    assert out["inputs_used"]["compare_heads"] == 6
    assert [r["heads"] for r in run({"compare_heads": ""})["head_comparison"]] == list(range(1, 7))


def test_heads_compared_go_as_far_as_the_person_picks_up_to_24():
    assert [r["heads"] for r in run({"compare_heads": 4})["head_comparison"]] == [1, 2, 3, 4]
    assert len(run({"compare_heads": "24"})["head_comparison"]) == 24
    with pytest.raises(calc.InputError) as err:
        run({"compare_heads": 25})
    assert (err.value.code, err.value.field, err.value.params) == ("at_most", "compare_heads", {"maximum": 24})
    with pytest.raises(calc.InputError) as err:
        run({"compare_heads": 0})
    assert (err.value.code, err.value.field) == ("at_least", "compare_heads")


def test_heads_compared_from_1_to_12_on_the_same_cycle():
    out = run({"compare_heads": 12})
    rows = out["head_comparison"]
    assert [r["heads"] for r in rows] == list(range(1, 13))
    six = rows[5]
    # the 6-head row is the picked machine's own result: 20.2 pieces per machine hour (SPEC 4)
    assert six["pieces_per_machine_hour"] == pytest.approx(out["capacity"]["pieces_per_machine_hour"])
    assert six["hours_per_order"] == pytest.approx(out["machine"]["hours_per_order"])
    assert six["weeks_for_order"] == pytest.approx(out["capacity"]["weeks_for_order"])
    # one head takes six times as long; twelve heads half as long for the pieces, the 15 min setup the same
    assert rows[0]["min_per_piece"] == pytest.approx(6 * six["min_per_piece"])
    assert rows[11]["hours_per_order"] * 60 - 15 == pytest.approx((six["hours_per_order"] * 60 - 15) / 2)
    for r in rows:
        assert r["pieces_per_week"] == pytest.approx(r["pieces_per_machine_hour"] * out["capacity"]["machine_hours_per_week"])


def test_two_layer_rule_doubles_backing_above_the_threshold():
    s = run(two_layer_rule=True)["backing"]
    # 10,000 > 7,000 -> 2 layers; 2 x 1,500 x 1.05 = 3,150 sheets
    assert s["layers"] == 2
    assert s["sheets_per_order_exact"] == pytest.approx(3150, abs=1e-9)


def test_gang_hooping_sews_every_piece_and_shares_only_the_hoop_and_color_changes():
    # Audit Jan 1 (owner "Act"): the hoop holds 2 pieces, so the cycle sews 20,000 stitches and trims 12 times;
    # colors change 4 times and the hoop once. 20,000 / 600 + (4 x 7 + 12 x 5 + 12) / 60 = 33.333 + 1.667 = 35 min;
    # the machine alone: 35 / (6 x 2) = 2.917 min a piece; backing 1 x 1 / 2 = 0.5 pieces per garment
    r = run({"pieces_per_hoop": 2}, operator_model_on=False)
    assert r["machine"]["cycle_stitches"] == 20000
    assert r["machine"]["cycle_min"] == pytest.approx(35, abs=1e-9)
    assert r["machine"]["min_per_piece"] == pytest.approx(35 / 12, abs=1e-9)
    assert r["backing"]["pieces_per_garment"] == 0.5
    # thread per piece is a piece's own, whatever the hoop holds
    assert r["needle"]["per_piece_m"] == pytest.approx(72, abs=1e-9)
    # gang hooping saves only the shared stops: 1 per hoop is 17.833 / 6 = 2.972 min a piece
    one = run(operator_model_on=False)["machine"]["min_per_piece"]
    assert one - r["machine"]["min_per_piece"] == pytest.approx((4 * 7 + 12) / 60 / 12, abs=1e-9)
    # with the operator model on, the machine side is 35 / 2 = 17.5 min a head against the operator's 2.5 x 4 = 10,
    # so the machine sets the pace: 17.5 / 6 = 2.917 min a piece
    on = run({"pieces_per_hoop": 2})
    assert on["operator"]["limited_by"] == "machine"
    assert on["machine"]["min_per_piece"] == pytest.approx(17.5 / 6, abs=1e-9)


def test_optional_events_add_to_the_cycle_on_every_head():
    m = run(bobbin_change_on=True, thread_break_on=True)["machine"]
    # owner, Jan 1, "Every head, off": on 6 heads, a bobbin lasts 33,333.3 stitches, so 10,000 / 33,333.3 x 6 = 1.8
    # changes x 60 s = 108 s; a break on any head stops the machine, 10,000 x 6 / 20,000 = 3 breaks x 90 s = 270 s
    assert m["optional_min"] == pytest.approx(378 / 60, abs=1e-9)
    assert m["cycle_min"] == pytest.approx(17.8333333 + 378 / 60, abs=1e-6)
    one = run({"machine_id": "machine-1"}, bobbin_change_on=True, thread_break_on=True)["machine"]
    assert one["optional_min"] == pytest.approx(63 / 60, abs=1e-9)


def test_cone_changes_count_every_piece_in_the_hoop_on_every_head():
    def cones(inputs):
        m = run(inputs, cone_change_on=True)["machine"]
        return next(e["per_cycle"] for e in m["optional_events"] if e["event"] == "cone_change")
    one_head = cones({"machine_id": "machine-1"})
    # one cycle sews the hoop's pieces on every head (Jan 1): 6 heads empty 6 times the thread of one, and two
    # pieces in the hoop twice the thread of one
    assert cones({}) == pytest.approx(6 * one_head, rel=1e-12)
    assert cones({"pieces_per_hoop": 2}) == pytest.approx(2 * 6 * one_head, rel=1e-12)


def test_breaks_and_bobbin_changes_are_off_by_default():
    assert run()["machine"]["optional_events"] == []


def test_a_setup_that_does_not_fit_before_the_due_date_stops_with_its_name():
    from datetime import date
    values = default_values()
    values.update(machine_hours_per_week=0.5)
    with pytest.raises(calc.InputError) as err:
        calc.calculate({**EXAMPLE, "due_date": "2027-01-05"}, values, seed_lists(), date(2027, 1, 4))
    assert (err.value.code, err.value.field) == ("setup_over_due", "due_date")


def test_topping_uses_its_own_fields_and_one_layer():
    t = run({"topping": True}, topping_supply="roll")["topping"]
    assert t["layers"] == 1
    assert t["rolls_up"] == 2


def test_basis_weight_gives_grams_only_when_entered():
    assert "grams_per_order" not in run()["backing"]
    s = run(stabilizer_basis_weight=2.0)["backing"]
    # 1,575 sheets x (10 x 12 x 0.00064516 m2) x 2 x 33.906 g/m2
    assert s["grams_per_order"] == pytest.approx(1575 * 120 * 0.00064516 * 2 * 33.906, abs=1e-6)
