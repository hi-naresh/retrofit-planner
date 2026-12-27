"""Expected values are the hand-worked example: £500, 200 kg and £100 a year, 40 years."""

import pytest

from retrofit.metrics import cost_per_tonne, lifetime_tonnes, payback_years
from retrofit.models import Measure

A = Measure("A", cost=500, co2_saved=200, bill_saved=100, lifetime=40)


def test_payback():
    assert payback_years(500, 100) == pytest.approx(5)


@pytest.mark.parametrize("bill_saved", [0, -20])
def test_never_pays_back_without_a_bill_saving(bill_saved):
    assert payback_years(500, bill_saved) is None


def test_lifetime_tonnes():
    assert lifetime_tonnes(A) == pytest.approx(8)


def test_cost_per_tonne():
    assert cost_per_tonne(A) == pytest.approx(62.5)


def test_no_cost_per_tonne_when_nothing_is_saved():
    assert cost_per_tonne(Measure("Z", 500, 0, 100, 40)) is None
