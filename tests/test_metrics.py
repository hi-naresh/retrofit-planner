"""Expected values are the hand-worked example: £500, 200 kg and £100 a year, 40 years."""

import pytest

from retrofit.metrics import (
    cost_per_tonne,
    lifetime_bills,
    lifetime_tonnes,
    payback_years,
    plan_bills_after,
    plan_lifetime_bills,
    plan_payback_years,
    saving_periods,
)
from retrofit.models import Measure, Plan

A = Measure("A", cost=500, co2_saved=200, bill_saved=100, lifetime=40)

LOFT = Measure("Loft", 750, 435, 190, 42, "insulation")
WALLS = Measure("Walls", 2200, 457, 200, 42, "insulation")
FLOOR = Measure("Floor", 2300, 126, 55, 42, "insulation")
DRAUGHTS = Measure("Draughts", 250, 126, 55, 10, "insulation")
HEAT_PUMP = Measure("Heat pump", 12000, 1396, 17, 15, "heating")
SOLAR = Measure("Solar", 7600, 521, 255, 25)


def test_lifetime_bills():
    """Draughts: £55 a year for 10 years."""
    assert lifetime_bills(DRAUGHTS) == 550


@pytest.mark.parametrize(
    "bill_saved, lifetime, expected",
    [(100, 40, 5), (100, 5, 5), (100, 4, None), (0, 40, None), (-20, 40, None)],
    ids=["pays back", "just pays back", "wears out first", "no saving", "bills go up"],
)
def test_payback_years(bill_saved, lifetime, expected):
    """£500 at £100 a year takes 5 years."""
    assert payback_years(Measure("Z", 500, 200, bill_saved, lifetime)) == expected


def test_lifetime_tonnes():
    assert lifetime_tonnes(A) == pytest.approx(8)


def test_cost_per_tonne():
    assert cost_per_tonne(A) == pytest.approx(62.5)


def test_no_cost_per_tonne_when_nothing_is_saved():
    assert cost_per_tonne(Measure("Z", 500, 0, 100, 40)) is None


@pytest.mark.parametrize(
    "measures, payback, bills",
    [
        ((LOFT, WALLS, FLOOR, DRAUGHTS), 13.9, 15986),
        ((DRAUGHTS, HEAT_PUMP, SOLAR), None, 7168),
        ((LOFT, WALLS, DRAUGHTS, HEAT_PUMP, SOLAR), None, 21204),
    ],
    ids=["£8,000", "£20,000", "£25,000"],
)
def test_payback_of_a_whole_plan(measures, payback, bills):
    """£8,000: alone the four save 1,144 kg and £500. Shares of the gas left:

    435/1823, 457/1823, 126/1823 and 126/1823 leave 0.7614 × 0.7493 × 0.9309 × 0.9309 = 49.44%.
    So they save 50.56% of 1,823 = 922 kg, and £500 × 922 ÷ 1,144 = £402.86 a year.
    Without draught-proofing, 46.89% is saved: £445 × 854.8 ÷ 1,018 = £373.68 a year.
    £402.86 × 10 = £4,029, and the last £1,471 ÷ £373.68 = 3.9 more years: 13.9.
    Over their lives: £4,029 + 32 × £373.68 = £15,986.
    """
    plan = Plan(measures, home_gas_co2=1823)
    assert plan_payback_years(plan) == (payback and pytest.approx(payback, abs=0.05))
    assert plan_lifetime_bills(plan) == pytest.approx(bills, abs=1)


@pytest.mark.parametrize("years, saved", [(2, 806), (10, 4029), (12, 4776), (50, 15986)])
def test_bills_saved_after_some_years(years, saved):
    """£402.86 a year for 10 years, then £373.68 once the draught-proofing wears out."""
    plan = Plan((LOFT, WALLS, FLOOR, DRAUGHTS), home_gas_co2=1823)
    assert plan_bills_after(plan, years) == pytest.approx(saved, abs=1)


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
