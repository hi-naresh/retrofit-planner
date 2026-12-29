"""Expected values are the hand-worked example: £500, 200 kg and £100 a year, 40 years."""

import pytest

from retrofit.metrics import (
    cost_per_tonne,
    lifetime_tonnes,
    payback_years,
    plan_payback_years,
    plan_share_earned_back,
    saving_periods,
    share_earned_back,
)
from retrofit.models import Measure, Plan

A = Measure("A", cost=500, co2_saved=200, bill_saved=100, lifetime=40)

LOFT = Measure("Loft", 750, 435, 190, 42, "insulation")
WALLS = Measure("Walls", 2200, 457, 200, 42, "insulation")
FLOOR = Measure("Floor", 2300, 126, 55, 42, "insulation")
DRAUGHTS = Measure("Draughts", 250, 126, 55, 10, "insulation")
HEAT_PUMP = Measure("Heat pump", 12000, 1396, 17, 15, "heating")
SOLAR = Measure("Solar", 7600, 521, 255, 25)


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


@pytest.mark.parametrize(
    "measures, payback, share",
    [
        ((LOFT, WALLS, FLOOR, DRAUGHTS), 11.1, 3.50),
        ((DRAUGHTS, HEAT_PUMP, SOLAR), None, 0.36),
        ((LOFT, WALLS, DRAUGHTS, HEAT_PUMP, SOLAR), 40.4, 1.03),
    ],
    ids=["£8,000", "£20,000", "£25,000"],
)
def test_payback_of_a_whole_plan(measures, payback, share):
    """£8,000: £500 a year for 10 years, then £445 a year for the last £500, is 11.1 years."""
    plan = Plan(measures, home_gas_co2=1823)
    assert plan_payback_years(plan) == (payback and pytest.approx(payback, abs=0.05))
    assert plan_share_earned_back(plan) == pytest.approx(share, abs=0.005)


def test_heat_pump_saves_more_once_the_insulation_wears_out():
    """Insulation halves the gas for 10 years, so the heat pump saves £50, then £100."""
    insulation = Measure("Insulation", 100, 500, 20, 10, "insulation")
    heat_pump = Measure("Heat pump", 100, 800, 100, 15, "heating")
    assert saving_periods(Plan((insulation, heat_pump), 1000)) == [(10, 70), (5, 100)]


def test_no_payback_when_later_years_lose_the_money_again():
    """£20 a year for 10 years covers £100, then the heater adds £10 a year for 20 years."""
    saver = Measure("Saver", 100, 10, 30, 10)
    heater = Measure("Heater", 0, 10, -10, 30)
    assert plan_payback_years(Plan((saver, heater), 1000)) is None
