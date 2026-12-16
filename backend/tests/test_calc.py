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
    assert yd(n["cone_length_m"]) == pytest.approx(5468.07, abs=5e-3)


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


def test_machine_time_cycle_13_667_min_2_278_per_piece_3_417_min_56_9_h():
    # 10,000 / 800 + (4 x 7 + 6 x 5 + 12) / 60 = 12.5 + 1.167 = 13.667 min; / 6 heads = 2.278 min
    # 250 cycles x 13.667 = 3,417 min = 56.9 machine hours
    m = run()["machine"]
    assert m["color_changes"] == 4
    assert m["cycle_min"] == pytest.approx(13.667, abs=5e-4)
    assert m["min_per_piece"] == pytest.approx(2.278, abs=5e-4)
    assert m["cycles_per_order"] == pytest.approx(250, abs=1e-9)
    assert m["min_per_order"] == pytest.approx(3417, abs=0.5)
    assert m["hours_per_order"] == pytest.approx(56.9, abs=0.05)


def test_capacity_26_3_pieces_per_machine_hour_and_per_week_at_the_legal_max():
    # 60 / 2.2778 = 26.34 pieces per machine hour; plan year 2027 -> 46 h; 26.34 x 46 = 1,211.7
    c = run()["capacity"]
    assert c["pieces_per_machine_hour"] == pytest.approx(26.3, abs=0.05)
    assert c["machine_hours_per_week"] == 46
    assert c["hours_source"] == "legal_max"
    assert c["pieces_per_week"] == pytest.approx(60 / (13.6666667 / 6) * 46, abs=1e-3)


def test_a_power_user_can_lower_machine_hours_but_not_above_the_legal_max():
    assert run(machine_hours_per_week=40)["capacity"]["machine_hours_per_week"] == 40
    with pytest.raises(calc.InputError) as err:
        run(machine_hours_per_week=50)
    assert err.value.code == "hours_above_legal"


@pytest.mark.parametrize("year,hours", [(2026, 48), (2027, 46), (2028, 44), (2029, 42), (2030, 40), (2035, 40)])
def test_legal_weekly_hours_follow_the_2026_reform(year, hours):
    assert calc.legal_weekly_hours(year) == hours


def test_bobbin_cross_check_an_l_bobbin_lasts_33_333_stitches():
    # 120 / (0.003 x 1.2) = 33,333 stitches against the 30,000-stitch bobbin change
    x = run()["cross_check"]
    assert x["bobbin_lasts_stitches"] == pytest.approx(33333, abs=0.5)
    assert x["bobbin_change_every_st"] == 30000


@pytest.mark.parametrize("missing", ["stitches", "colors", "quantity", "hoop_id"])
def test_a_missing_required_input_stops_with_its_name_never_0(missing):
    with pytest.raises(calc.InputError) as err:
        run({missing: None})
    assert err.value.field == missing
    assert err.value.code == "required"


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


def test_per_color_rows_that_do_not_add_up_are_warned_by_row():
    rows = [{"stitches": 4000, "thread_item_id": "thread-1"}]
    w = run({"stitches_per_color": rows})["warnings"]
    codes = {x["code"] for x in w}
    assert {"color_rows_differ", "color_stitches_differ"} <= codes
    assert all(x["row"] == "stitches_per_color" for x in w if x["code"].startswith("color_"))


def test_waste_outside_5_to_30_percent_is_warned():
    assert any(w["code"] == "waste_outside" for w in run(thread_waste_percent=35)["warnings"])
    assert not run()["warnings"]


def test_two_layer_rule_doubles_backing_above_the_threshold():
    s = run(two_layer_rule=True)["backing"]
    # 10,000 > 7,000 -> 2 layers; 2 x 1,500 x 1.05 = 3,150 sheets
    assert s["layers"] == 2
    assert s["sheets_per_order_exact"] == pytest.approx(3150, abs=1e-9)


def test_gang_hooping_divides_machine_time_and_backing_per_piece():
    r = run({"pieces_per_hoop": 2})
    # 13.667 x 1 / (6 x 2) = 1.139 min; backing 1 x 1 / 2 = 0.5 pieces per garment
    assert r["machine"]["min_per_piece"] == pytest.approx(13.6666667 / 12, abs=1e-6)
    assert r["backing"]["pieces_per_garment"] == 0.5


def test_optional_events_add_to_the_cycle():
    m = run(bobbin_change_on=True, thread_break_on=True)["machine"]
    # 10,000 / 30,000 x 60 s = 20 s; 10,000 / 20,000 x 90 s = 45 s; 65 s = 1.0833 min
    assert m["optional_min"] == pytest.approx(65 / 60, abs=1e-9)
    assert m["cycle_min"] == pytest.approx(13.6666667 + 65 / 60, abs=1e-6)


def test_topping_uses_its_own_fields_and_one_layer():
    t = run({"topping": True}, topping_supply="roll")["topping"]
    assert t["layers"] == 1
    assert t["rolls_up"] == 2


def test_basis_weight_gives_grams_only_when_entered():
    assert "grams_per_order" not in run()["backing"]
    s = run(stabilizer_basis_weight=2.0)["backing"]
    # 1,575 sheets x (10 x 12 x 0.00064516 m2) x 2 x 33.906 g/m2
    assert s["grams_per_order"] == pytest.approx(1575 * 120 * 0.00064516 * 2 * 33.906, abs=1e-6)
