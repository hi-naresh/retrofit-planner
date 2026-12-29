"""Numbers that describe one measure on its own."""

KG_PER_TONNE = 1000


def payback_years(measure):
    """Years until bill savings cover the cost, or None if it wears out first."""
    if measure.bill_saved <= 0:
        return None
    years = measure.cost / measure.bill_saved
    return years if years <= measure.lifetime else None


def lifetime_tonnes(measure):
    """Tonnes of CO2 saved over the measure's whole life."""
    return measure.co2_saved / KG_PER_TONNE * measure.lifetime


def cost_per_tonne(measure):
    """£ spent per tonne of CO2 saved, or None if it saves none."""
    tonnes = lifetime_tonnes(measure)
    if tonnes == 0:
        return None
    return measure.cost / tonnes
