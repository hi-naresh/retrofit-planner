"""Expected values are the hand-worked example: £500, 200 kg and £100 a year, 40 years."""

import pytest

from retrofit.metrics import cost_per_tonne, lifetime_tonnes, payback_years, share_earned_back
from retrofit.models import Measure

A = Measure("A", cost=500, co2_saved=200, bill_saved=100, lifetime=40)


@pytest.mark.parametrize(
    "bill_saved, lifetime, expected",
    [(100, 40, 8), (100, 5, 1), (100, 4, 0.8), (0, 40, 0), (-20, 40, -1.6)],
    ids=["many times over", "just pays for itself", "wears out first", "no saving", "bills go up"],
)
def test_share_earned_back(bill_saved, lifetime, expected):
    """£500 measure: £100 a year for 5 years earns back exactly its cost."""
    measure = Measure("Z", 500, 200, bill_saved, lifetime)
    assert share_earned_back(measure) == pytest.approx(expected)


@pytest.mark.parametrize(
    "bill_saved, lifetime, expected",
    [(100, 40, 5), (100, 5, 5), (100, 4, None), (0, 40, None), (-20, 40, None)],
    ids=["pays back", "just pays back", "wears out first", "no saving", "bills go up"],
)
def test_payback_years(bill_saved, lifetime, expected):
    """£500 at £100 a year takes 5 years."""
    assert payback_years(Measure("Z", 500, 200, bill_saved, lifetime)) == expected


def test_no_share_earned_back_when_it_is_free():
    assert share_earned_back(Measure("Z", 0, 200, 100, 40)) is None


def test_lifetime_tonnes():
    assert lifetime_tonnes(A) == pytest.approx(8)


def test_cost_per_tonne():
    assert cost_per_tonne(A) == pytest.approx(62.5)


def test_no_cost_per_tonne_when_nothing_is_saved():
    assert cost_per_tonne(Measure("Z", 500, 0, 100, 40)) is None
