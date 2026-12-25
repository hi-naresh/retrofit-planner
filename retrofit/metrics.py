"""Numbers that describe one measure or a whole plan."""

KG_PER_TONNE = 1000


def payback_years(cost, bill_saved):
    """Years until bill savings cover the cost, or None if they never do."""
    if bill_saved <= 0:
        return None
    return cost / bill_saved


def lifetime_tonnes(measure):
    """Tonnes of CO2 saved over the measure's whole life."""
    return measure.co2_saved / KG_PER_TONNE * measure.lifetime


def cost_per_tonne(measure):
    """£ spent per tonne of CO2 saved, or None if it saves none."""
    tonnes = lifetime_tonnes(measure)
    if tonnes == 0:
        return None
    return measure.cost / tonnes
