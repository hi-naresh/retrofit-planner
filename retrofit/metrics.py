"""Numbers that describe one measure on its own, or a whole plan."""

from dataclasses import replace

KG_PER_TONNE = 1000


def payback_years(measure):
    """Years until lower bills cover the cost, or None if it wears out first."""
    if measure.bill_saved <= 0:
        return None
    years = measure.cost / measure.bill_saved
    return years if years <= measure.lifetime else None


def share_earned_back(measure):
    """Share of the cost that lower bills repay before the measure wears out.

    1 means it just pays for itself. None if it costs nothing.
    """
    if measure.cost == 0:
        return None
    return measure.bill_saved * measure.lifetime / measure.cost


def lifetime_tonnes(measure):
    """Tonnes of CO2 saved over the measure's whole life."""
    return measure.co2_saved / KG_PER_TONNE * measure.lifetime


def cost_per_tonne(measure):
    """£ spent per tonne of CO2 saved, or None if it saves none."""
    tonnes = lifetime_tonnes(measure)
    if tonnes == 0:
        return None
    return measure.cost / tonnes


def plan_payback_years(plan):
    """Years until the whole plan has covered its cost, or None if it never does."""
    periods = saving_periods(plan)
    if sum(length * saving for length, saving in periods) < plan.cost:
        return None
    years = earned = 0
    for length, saving in periods:
        if saving > 0 and earned + length * saving >= plan.cost:
            return years + (plan.cost - earned) / saving
        years += length
        earned += length * saving
    return None


def plan_share_earned_back(plan):
    """Share of the plan's cost that lower bills repay before everything wears out."""
    if plan.cost == 0:
        return None
    return sum(length * saving for length, saving in saving_periods(plan)) / plan.cost


def saving_periods(plan):
    """How many years the plan saves each amount: [(years, £ a year), ...].

    The amount changes whenever a measure wears out. When insulation goes, the
    heat pump has more gas to replace, so the rest of the plan is worked out again.
    """
    periods = []
    start = 0
    for end in sorted({m.lifetime for m in plan.measures}):
        working = tuple(m for m in plan.measures if m.lifetime >= end)
        periods.append((end - start, replace(plan, measures=working).bill_saved))
        start = end
    return periods
