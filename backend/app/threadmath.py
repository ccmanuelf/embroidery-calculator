"""Shared thread math: a MARKED COPY.

Owner: the thread consumption calculator (repository thread-consumption-calculator). This file is an exact copy of the
shared math that calculator owns, written from its spec, "Thread consumption calculator spec", document revision 90
(section 3, the formulas, and section 5, the known-answer tests), before that calculator's first release. It is a
copy, never an import (Calculator conventions note v1.1, section 8). Change it only when the owner's version changes,
and run the same known-answer tests (backend/tests/test_threadmath.py).

What it holds: unit conversions, weight from tex, waste applied once, and the cone count rule. No rounding happens
here; only what is shown is rounded.
"""

import math

THREADMATH_SOURCE = "Thread consumption calculator spec, document revision 90"

# Exact by definition: the international yard and inch (1959) and the avoirdupois pound.
METERS_PER_YARD = 0.9144
MM_PER_INCH = 25.4
GRAMS_PER_POUND = 453.59237


def yards_from_meters(meters: float) -> float:
    return meters / METERS_PER_YARD


def meters_from_yards(yards: float) -> float:
    return yards * METERS_PER_YARD


def mm_from_inches(inches: float) -> float:
    return inches * MM_PER_INCH


def inches_from_mm(mm: float) -> float:
    return mm / MM_PER_INCH


def grams_from_meters(meters: float, tex: float) -> float:
    """Tex is grams per 1,000 meters, so grams = meters x tex / 1,000."""
    return meters * tex / 1000


def pounds_from_grams(grams: float) -> float:
    return grams / GRAMS_PER_POUND


def with_waste(meters: float, waste_percent: float) -> float:
    """Waste is applied once: length x (1 + waste / 100)."""
    return meters * (1 + waste_percent / 100)


def whole_up(exact: float) -> int:
    """Rounds up to a whole number for buying. The exact figure is kept and shown beside it.

    A float that sits a hair above a whole number only because of binary arithmetic (2.0000000000000004) is that whole
    number: the value is first rounded to 9 decimals, far below any digit the app shows.
    """
    return math.ceil(round(exact, 9))


def cones(meters: float, cone_length_m: float) -> tuple[float, int]:
    """Cones for a length of one thread item: (exact, rounded up to whole cones for buying)."""
    exact = meters / cone_length_m
    return exact, whole_up(exact)
