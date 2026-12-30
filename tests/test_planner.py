"""Uses the three measures from NOTES.md, where every answer can be checked by hand."""

import pytest

from retrofit.models import Measure
from retrofit.planner import best_plan, change_cost, greedy_plan, use_grants


def measure(name, cost, co2_saved):
    return Measure(name, cost, co2_saved, bill_saved=0, lifetime=1)


A = measure("A", 500, 200)
B = measure("B", 1500, 450)
C = measure("C", 2000, 500)
EXAMPLE_MEASURES = [A, B, C]
GAS = 1000  # any number works: none of these measures touch the gas


def names(plan):
    return {m.name for m in plan.measures}


@pytest.mark.parametrize(
    "budget, expected, co2",
    [
        (0, set(), 0),
        (499, set(), 0),
        (500, {"A"}, 200),
        (2000, {"A", "B"}, 650),
        (2500, {"A", "C"}, 700),
        (4000, {"A", "B", "C"}, 1150),
        (99999, {"A", "B", "C"}, 1150),
    ],
)
def test_best_plan(budget, expected, co2):
    plan = best_plan(EXAMPLE_MEASURES, budget, GAS)
    assert names(plan) == expected
    assert plan.co2_saved == co2


def test_tie_goes_to_the_cheaper_plan():
    dear, cheap = measure("Dear", 900, 100), measure("Cheap", 400, 100)
    assert names(best_plan([dear, cheap], 900, GAS)) == {"Cheap"}


def test_no_measures_gives_an_empty_plan():
    assert best_plan([], 1000, GAS).measures == ()


def test_greedy_matches_best_at_2000():
    assert names(greedy_plan(EXAMPLE_MEASURES, 2000, GAS)) == {"A", "B"}


def test_greedy_loses_at_2500():
    """Greedy takes A and B, leaving £500. That is too little for C."""
    assert greedy_plan(EXAMPLE_MEASURES, 2500, GAS).co2_saved == 650
    assert best_plan(EXAMPLE_MEASURES, 2500, GAS).co2_saved == 700


def test_greedy_takes_free_measures():
    assert names(greedy_plan([measure("Free", 0, 10)], 0, GAS)) == {"Free"}


def test_change_cost_leaves_the_original_alone():
    changed = change_cost(EXAMPLE_MEASURES, "C", 20)
    assert changed[2].cost == pytest.approx(2400)
    assert C.cost == 2000


def test_change_cost_rejects_an_unknown_name():
    with pytest.raises(ValueError, match="no measure called 'D'"):
        change_cost(EXAMPLE_MEASURES, "D", 20)


@pytest.mark.parametrize(
    "cost, wanted, expected",
    [(12000, True, (4500, 7500)), (12000, False, (12000, 0)), (5000, True, (0, 5000))],
    ids=["taken off", "not wanted", "never more than the cost"],
)
def test_use_grants(cost, wanted, expected):
    [result] = use_grants([Measure("Heat pump", cost, 1396, 17, 15, "heating", 7500)], wanted)
    assert (result.cost, result.grant) == expected
