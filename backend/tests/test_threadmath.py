"""Known-answer tests for the marked copy of the shared thread math.

The same answers the thread consumption calculator's spec (document revision
90, section 5) gives, so one input never gets two answers.
"""

import pytest

from app import threadmath as tm


def test_ka8_100_m_of_tex_40_weighs_4_g_and_is_109_361_yd():
    # 100 x 40 / 1,000 = 4 g; 100 / 0.9144 = 109.361 yd
    assert tm.grams_from_meters(100, 40) == pytest.approx(4, abs=1e-9)
    assert tm.yards_from_meters(100) == pytest.approx(109.361, abs=5e-4)


def test_ka_lb_11_065_22_m_of_tex_27_is_298_7609_g_and_0_6587_lb():
    # 11,065.22 x 27 / 1,000 = 298.76094 g; / 453.59237 = 0.65865 lb
    grams = tm.grams_from_meters(11065.22, 27)
    assert grams == pytest.approx(298.7609, abs=5e-5)
    assert tm.pounds_from_grams(grams) == pytest.approx(0.6587, abs=5e-5)


def test_reference_example_3_7_288_6_m_on_5_000_m_cones_buys_2():
    # 7,288.6 / 5,000 = 1.45772 -> 2 whole cones
    exact, up = tm.cones(7288.6, 5000)
    assert exact == pytest.approx(1.45772, abs=1e-9)
    assert up == 2


def test_worked_example_needle_thread_2_21_cones_buys_3():
    # 11,065.22 / 5,000 = 2.213 -> 3; 11,065.22 m = 12,101.07 yd
    exact, up = tm.cones(11065.22, 5000)
    assert exact == pytest.approx(2.21, abs=5e-3)
    assert up == 3
    assert tm.yards_from_meters(11065.22) == pytest.approx(12101.07, abs=5e-3)


def test_worked_example_looper_thread_9_98_cones_buys_10():
    # 49,895.38 / 5,000 = 9.979 -> 10; 49,895.38 m = 54,566.25 yd
    exact, up = tm.cones(49895.38, 5000)
    assert exact == pytest.approx(9.98, abs=5e-3)
    assert up == 10
    assert tm.yards_from_meters(49895.38) == pytest.approx(54566.25, abs=5e-3)


def test_ka_e1_waste_applied_once():
    # 2.88 m net x 1.15 = 3.312 m, never 2.88 x 1.15 x 1.15
    assert tm.with_waste(2.88, 15) == pytest.approx(3.312, abs=1e-9)


def test_hand_check_44_1743_m_is_48_3097_yd():
    # Both figures are shown to 4 decimals in the thread spec, so each carries up
    # to 0.00005 of rounding; 44.1743 / 0.9144 = 48.30960 and 48.3097 x 0.9144 = 44.17439.
    assert tm.yards_from_meters(44.1743) == pytest.approx(48.3097, abs=1.5e-4)
    assert tm.meters_from_yards(48.3097) == pytest.approx(44.1743, abs=1.5e-4)


def test_a_whole_number_of_cones_is_not_rounded_up_by_float_noise():
    # 0.1 x 3 = 0.30000000000000004 in floating point; 3 cones of 0.1, not 4
    assert tm.whole_up(0.1 * 3 * 10) == 3
    assert tm.cones(15000, 5000) == (3.0, 3)


def test_inches_and_millimeters_are_exact_by_definition():
    assert tm.mm_from_inches(1) == 25.4
    assert tm.inches_from_mm(25.4) == 1


def test_the_copy_names_the_spec_revision_it_came_from():
    assert tm.THREADMATH_SOURCE == "Thread consumption calculator spec, document revision 90"
