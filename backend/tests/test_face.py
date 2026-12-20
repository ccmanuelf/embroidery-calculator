"""The embroidery floor's own answers (owner, Dec 20): the rate per hour and per shift, per head, per operator and for
the whole job; the time to finish in hours, shifts and weeks; the people needed, how long a head waits for its
operator, and, with a due date, whether the order fits and the heads and people that would finish it by then.

Known answers are worked by hand from the seed defaults (8 h shift, 2.5 min handling, 4 heads per operator, 46 h a
week for plan year 2027), the SPEC's S7 case and its worked example.
"""
from datetime import date, timedelta

import pytest

from app import calc
from app.defaults import default_values, seed_lists

SMALL_LOGO = {"stitches": 2000, "colors": 3, "quantity": 1000, "machine_id": "machine-1"}
EXAMPLE = {"stitches": 10000, "colors": 5, "trims": 6, "quantity": 1500, "machine_id": "machine-2"}
TODAY = date(2027, 1, 4)


def run(inputs, today=TODAY, **settings):
    values = default_values()
    values.update(settings)
    return calc.calculate(inputs, values, seed_lists(), today=today)


def test_the_s7_case_rates_48_a_head_and_192_an_operator_in_a_shift():
    rt = run(SMALL_LOGO)["rate"]
    assert rt["shift_hours"] == 8
    # 10 min a head: 6 an hour, 48 in 8 h; the operator's 4 heads: 24 an hour, 192 a shift; the job is the one head
    assert rt["per_head_hour"] == pytest.approx(6, abs=1e-9)
    assert rt["per_head_shift"] == pytest.approx(48, abs=1e-9)
    assert rt["per_operator_hour"] == pytest.approx(24, abs=1e-9)
    assert rt["per_operator_shift"] == pytest.approx(192, abs=1e-9)
    assert rt["per_job_hour"] == pytest.approx(6, abs=1e-9)
    assert rt["per_job_shift"] == pytest.approx(48, abs=1e-9)
    # 1,000 pieces x 10 min = 10,000 min = 166.67 h = 20.83 shifts of 8 h
    assert rt["shifts_for_order"] == pytest.approx(10000 / 60 / 8, abs=1e-9)


def test_six_heads_per_operator_rate_32_a_head_and_still_192_an_operator():
    rt = run({**SMALL_LOGO, "heads_per_operator": "6"})["rate"]
    assert rt["per_head_shift"] == pytest.approx(32, abs=1e-9)
    assert rt["per_operator_shift"] == pytest.approx(192, abs=1e-9)


def test_the_worked_example_rates_its_heads_at_the_machines_pace():
    out = run(EXAMPLE)
    rt = out["rate"]
    # the machine limits: 13.667 min a head, 4.39 an hour, 35.12 a shift; 6 heads: 26.34 an hour (the known answer)
    assert rt["per_head_hour"] == pytest.approx(60 / (13 + 2 / 3), abs=1e-9)
    assert rt["per_head_shift"] == pytest.approx(480 / (13 + 2 / 3), abs=1e-9)
    assert rt["per_job_hour"] == pytest.approx(out["capacity"]["pieces_per_machine_hour"], abs=1e-12)
    assert round(rt["per_job_hour"], 1) == 26.3
    # 4 heads at the machine's pace: 4 x 4.39 = 17.56 an hour
    assert rt["per_operator_hour"] == pytest.approx(4 * 60 / (13 + 2 / 3), abs=1e-9)


def test_a_longer_shift_changes_only_the_per_shift_numbers():
    base, long = run(SMALL_LOGO), run(SMALL_LOGO, shift_hours=10)
    assert long["rate"]["per_head_shift"] == pytest.approx(60, abs=1e-9)
    assert long["rate"]["shifts_for_order"] == pytest.approx(base["rate"]["shifts_for_order"] * 0.8, abs=1e-9)
    for key in ("machine", "capacity", "operator", "head_comparison"):
        assert long[key] == base[key], key


def test_the_operator_model_off_has_no_operator_rate():
    rt = run(SMALL_LOGO, operator_model_on=False)["rate"]
    assert rt["per_operator_hour"] is None and rt["per_operator_shift"] is None
    # 2.9333 min a head on one head
    assert rt["per_head_hour"] == pytest.approx(60 / (2.5 + 26 / 60), abs=1e-9)


def test_a_head_waits_for_its_operator_only_when_the_operator_sets_the_pace():
    small = run(SMALL_LOGO)["operator"]
    # 10 min the operator's round against 5.2333 min the head's own: it waits 4.7667 min a piece
    assert small["head_wait_min"] == pytest.approx(10 - (2.5 + 14 / 60 + 2.5), abs=1e-9)
    assert run(EXAMPLE)["operator"]["head_wait_min"] == 0


def test_a_due_date_says_whether_the_order_fits_and_what_would_finish_it():
    # 1,000 pieces at 10 min a head on one head: 166.67 machine hours. 14 days = 2 weeks = 92 machine hours: short
    due = run({**SMALL_LOGO, "due_date": (TODAY + timedelta(days=14)).isoformat()})["due"]
    assert due["days_left"] == 14 and due["weeks_left"] == pytest.approx(2)
    assert due["hours_available"] == pytest.approx(92, abs=1e-9)
    assert due["hours_spare"] == pytest.approx(92 - 10000 / 60, abs=1e-9)
    assert due["fits"] is False
    # heads to finish by then: 10 min x 1,000 / (92 h x 60) = 1.81 heads, so 2; at 4 heads an operator: 1 person
    assert due["heads_needed_exact"] == pytest.approx(10000 / (92 * 60), abs=1e-9)
    assert due["heads_needed"] == 2
    assert due["operators_needed_exact"] == pytest.approx(0.5) and due["people_needed"] == 1
    # four weeks: 184 h, the order fits with 17.33 h to spare, on the one head it has
    later = run({**SMALL_LOGO, "due_date": (TODAY + timedelta(days=28)).isoformat()})["due"]
    assert later["fits"] is True and later["hours_spare"] == pytest.approx(184 - 10000 / 60, abs=1e-9)
    assert later["heads_needed"] == 1


def test_a_due_date_with_the_operator_model_off_counts_heads_only():
    due = run({**SMALL_LOGO, "due_date": (TODAY + timedelta(days=7)).isoformat()}, operator_model_on=False)["due"]
    # 2.9333 min a head x 1,000 = 48.89 h against 46 h: 1.06 heads, so 2; no people without the operator model
    assert due["heads_needed"] == 2 and due["people_needed"] is None and due["operators_needed_exact"] is None


def test_no_due_date_leaves_the_due_answer_out():
    out = run(SMALL_LOGO)
    assert out["due"] is None and out["inputs_used"]["due_date"] is None
    assert "due_date" not in out["defaults_used"]


@pytest.mark.parametrize("value, code", [
    (TODAY.isoformat(), "due_after_today"),
    ((TODAY - timedelta(days=1)).isoformat(), "due_after_today"),
    ("2027-02-30", "not_a_date"),
    ("next week", "not_a_date"),
    (20270115, "not_a_date"),
    ((TODAY + timedelta(days=calc.MAX_DUE_DAYS + 1)).isoformat(), "due_too_far"),
])
def test_a_due_date_must_be_a_date_after_today(value, code):
    with pytest.raises(calc.InputError) as err:
        run({**SMALL_LOGO, "due_date": value})
    assert err.value.code == code and err.value.field == "due_date"


def test_a_result_saved_before_the_rate_existed_gets_it_from_its_own_numbers():
    out = run(SMALL_LOGO)
    old = {k: v for k, v in out.items() if k not in ("rate", "due")}
    filled = calc.with_face(old, {})
    assert filled["rate"] == pytest.approx(out["rate"])
    assert filled["due"] is None
    # with the shift length its settings carry
    assert calc.with_face(old, {"shift_hours": 12})["rate"]["per_head_shift"] == pytest.approx(72, abs=1e-9)
    assert calc.with_face(out, {"shift_hours": 12}) is out
