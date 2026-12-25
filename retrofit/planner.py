"""Two ways to choose measures within a budget."""

from itertools import combinations

from retrofit.models import Plan


def best_plan(measures, budget):
    """Check every combination and return the one that saves the most CO2.

    If two save the same, the cheaper one wins. This is exact, but the work
    doubles with each extra measure: 8 measures is 256 combinations.
    """
    best = Plan()
    for size in range(1, len(measures) + 1):
        for chosen in combinations(measures, size):
            plan = Plan(chosen)
            if plan.cost > budget:
                continue
            if (plan.co2_saved, -plan.cost) > (best.co2_saved, -best.cost):
                best = plan
    return best


def greedy_plan(measures, budget):
    """Take the best CO2 per £ first, skipping whatever doesn't fit.

    This is fast, but it can miss the best plan.
    """
    chosen = []
    remaining = budget
    for measure in sorted(measures, key=co2_per_pound, reverse=True):
        if measure.cost <= remaining:
            chosen.append(measure)
            remaining -= measure.cost
    return Plan(tuple(chosen))


def co2_per_pound(measure):
    if measure.cost == 0:
        return float("inf")
    return measure.co2_saved / measure.cost
