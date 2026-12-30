"""Two ways to choose measures within a budget."""

from dataclasses import replace
from itertools import combinations

from retrofit.models import Plan


def best_plan(measures, budget, home_gas_co2):
    """Check every combination and return the one that saves the most CO2.

    If two save the same, the cheaper one wins. This is exact, but the work
    doubles with each extra measure: 8 measures is 256 combinations.
    """
    best = Plan((), home_gas_co2)
    for size in range(1, len(measures) + 1):
        for chosen in combinations(measures, size):
            plan = Plan(chosen, home_gas_co2)
            if plan.cost > budget:
                continue
            if (plan.co2_saved, -plan.cost) > (best.co2_saved, -best.cost):
                best = plan
    return best


def greedy_plan(measures, budget, home_gas_co2):
    """Take the best CO2 per £ first, skipping whatever doesn't fit.

    It ranks each measure on its own, so it ignores overlap when choosing.
    This is fast, but it can miss the best plan.
    """
    chosen = []
    remaining = budget
    for measure in sorted(measures, key=co2_per_pound, reverse=True):
        if measure.cost <= remaining:
            chosen.append(measure)
            remaining -= measure.cost
    return Plan(tuple(chosen), home_gas_co2)


def co2_per_pound(measure):
    if measure.cost == 0:
        return float("inf")
    return measure.co2_saved / measure.cost


def use_grants(measures, wanted=True):
    """Return a copy of the list with each grant taken off the cost, or left out if not wanted."""
    result = []
    for m in measures:
        grant = min(m.grant, m.cost) if wanted else 0
        result.append(replace(m, cost=m.cost - grant, grant=grant))
    return result


def same_measures(plan, measures, home_gas_co2):
    """The same choice as the plan, with the savings from another list of measures."""
    names = [m.name for m in plan.measures]
    return Plan(tuple(m for m in measures if m.name in names), home_gas_co2)


def change_cost(measures, name, percent):
    """Return a copy of the list with one measure's cost changed by a percentage."""
    if name not in [m.name for m in measures]:
        raise ValueError(f"no measure called {name!r}")
    return [
        replace(m, cost=m.cost * (1 + percent / 100)) if m.name == name else m
        for m in measures
    ]
