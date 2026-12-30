"""Numbers that describe one measure on its own, or a whole plan."""

from dataclasses import replace

KG_PER_TONNE = 1000


def payback_years(measure):
    """Years until lower bills cover the cost, or None if it wears out first."""
    if measure.bill_saved <= 0:
        return None
    years = measure.cost / measure.bill_saved
    return years if years <= measure.lifetime else None


def lifetime_bills(measure):
    """£ of energy bills avoided before the measure wears out, at today's prices."""
    return measure.bill_saved * measure.lifetime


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
    if plan_lifetime_bills(plan) < plan.cost:
        return None
    years = earned = 0
    for length, saving in saving_periods(plan):
        if saving > 0 and earned + length * saving >= plan.cost:
            return years + (plan.cost - earned) / saving
        years += length
        earned += length * saving
    return None


def plan_lifetime_bills(plan):
    """£ of energy bills avoided before everything in the plan wears out."""
    return sum(length * saving for length, saving in saving_periods(plan))


def plan_bills_after(plan, years):
    """£ of energy bills avoided in the first years, as measures wear out."""
    saved = start = 0
    for length, saving in saving_periods(plan):
        saved += min(length, max(years - start, 0)) * saving
        start += length
    return saved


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
