"""Turn a plan into the table and notes, as text."""

from dataclasses import replace

from retrofit.metrics import (
    cost_per_tonne,
    lifetime_bills,
    payback_years,
    plan_bills_after,
    plan_lifetime_bills,
    plan_payback_years,
)

# Two heading lines, width, and whether the short report shows it.
COLUMNS = [
    ("", "Cost", 9, True),
    ("CO2 reduced", "per year", 13, True),
    ("Bills cut", "per year", 11, True),
    ("", "Lasts", 10, True),
    ("Pays", "back in", 12, True),
    ("Bills saved", "over its life", 15, True),
    ("As share", "of cost", 10, False),
    ("Cost per", "tonne", 11, False),
]


def payback_order(measure):
    """Fastest payback first. Any that never pay back go last, by the share of cost they recover."""
    years_taken = payback_years(measure)
    if years_taken is not None:
        return 0, years_taken
    return 1, -lifetime_bills(measure) / max(measure.cost, 1)


SORTS = {
    "payback": payback_order,
    "bills": lambda measure: -measure.bill_saved,
    "co2": lambda measure: -measure.co2_saved,
}


def report(plan, budget, explain=False, normal=None, sort="payback"):
    """Describe a plan. With --cautious, normal is the same plan with its usual savings.

    sort only changes the order of the rows, never the plan.
    """
    rows = [
        [
            m.name,
            pounds(m.cost),
            kg(m.co2_saved),
            pounds(m.bill_saved),
            f"{m.lifetime:g} years",
            years(payback_years(m)),
            pounds(lifetime_bills(m)),
            share(lifetime_bills(m), m.cost),
            pounds(cost_per_tonne(m)),
        ]
        for m in sorted(plan.measures, key=SORTS[sort])
    ]
    heating = next((m for m in plan.measures if m.type == "heating"), None)
    insulation = [m for m in plan.measures if m.type == "insulation"]
    has_overlap = len(insulation) > 1 or (heating is not None and plan.gas_left < 1)
    if has_overlap:
        # From the printed figures, so that the rows always add up to the total.
        co2 = round(plan.co2_saved) - sum(round(m.co2_saved) for m in plan.measures)
        bills = round(plan.bill_saved) - sum(round(m.bill_saved) for m in plan.measures)
        life = round(plan_lifetime_bills(plan))
        life -= sum(round(lifetime_bills(m)) for m in plan.measures)
        rows.append(["Overlap", "", kg(co2), pounds(bills), "", "", pounds(life), "", ""])
    if normal:
        title = f"Best plan for £{budget:,.0f}, checked with lower savings"
        totals = [total_row("Total, lower savings", plan), total_row("Total, normal", normal)]
        co2_lost = round(normal.co2_saved) - round(plan.co2_saved)
        bills_lost = round(normal.bill_saved) - round(plan.bill_saved)
        notes = [
            "This is the same plan as without --cautious. If savings are lower than expected,",
            f"it saves {kg(co2_lost)} less CO2 and {pounds(bills_lost)} less on bills each year.",
        ]
    else:
        title = f"Best plan for £{budget:,.0f}"
        totals = [total_row("Total", plan)]
        notes = [f"{pounds(budget - plan.cost)} of your budget is left."]

    if explain:
        notes += full_notes(plan, has_overlap, heating)
    else:
        if has_overlap:
            notes.append("Overlap: insulation leaves less gas for the other measures to save.")
    for m in plan.measures:
        if m.grant:
            notes += grant_notes(m)
            if explain:
                notes.append("Cost per tonne is what you pay, after the grant.")
    notes += [
        "Bills saved over its life: energy bills you avoid until it wears out, at today's",
        "prices, before taking off the cost. It is money you don't spend, not money paid to you.",
    ]
    if None in [plan_payback_years(plan), *(payback_years(m) for m in plan.measures)]:
        notes.append("A dash means it wears out before it pays for itself.")
    if any(m.bill_saved < 0 for m in plan.measures):
        notes.append("A measure with a minus under Bills cut adds to your bills.")

    return "\n".join([title, "", *table(rows, totals, explain), "", *notes])


def grant_notes(heat_pump):
    return [
        f"Grant: the heat pump is {pounds(heat_pump.cost + heat_pump.grant)}, less "
        f"{pounds(heat_pump.grant)} from the Boiler Upgrade Scheme.",
        "You are likely to qualify if you own the home, it is in England or Wales, and the",
        "heat pump replaces a boiler or electric heating. Most new builds and social housing",
        "don't qualify, nor do homes already funded for a heat pump. Your installer confirms it.",
        "To plan without the grant, add --no-grant",
    ]


def timeline(plan, cautious=False):
    """How much of the cost has come back after 2, 5 and 10 years, for the whole plan."""
    lines = [
        "Getting your money back" + (", with lower savings" if cautious else ""),
        "",
        "               Bills saved   Share of cost   Still to",
        "                    so far       recovered    recover",
        "-----------------------------------------------------",
    ]
    for after in (2, 5, 10):
        saved = round(plan_bills_after(plan, after))
        recovered = min(max(saved, 0), plan.cost)
        left = max(plan.cost - saved, 0)
        lines.append(
            f"{f'After {after} years':<14}{pounds(saved):>12}"
            f"{share(recovered, plan.cost):>16}{pounds(left):>11}"
        )
    payback = plan_payback_years(plan)
    if payback is None:
        lines += ["", "The plan wears out before it pays for itself."]
    else:
        lines += ["", f"Fully paid back after {years(payback)}."]
    return "\n".join(lines)


def total_row(name, plan):
    return [
        name,
        pounds(plan.cost),
        kg(plan.co2_saved),
        pounds(plan.bill_saved),
        "",
        years(plan_payback_years(plan)),
        pounds(plan_lifetime_bills(plan)),
        share(plan_lifetime_bills(plan), plan.cost),
        "",
    ]


def full_notes(plan, has_overlap, heating):
    """The notes for --explain. heating is the plan's heating measure, or None."""
    notes = []
    if has_overlap:
        notes += [
            "Each row shows the measure on its own. Overlap: insulation leaves less gas",
            "for the other measures to save, so their savings can't simply be added.",
        ]
    if has_overlap and heating:
        alone = cost_per_tonne(heating)
        in_plan = cost_per_tonne(
            replace(heating, co2_saved=heating.co2_saved * plan.gas_left)
        )
        if in_plan is not None:
            notes.append(
                f"With the overlap counted, the heat pump costs about {pounds(in_plan)} per "
                f"tonne, not {pounds(alone)}."
            )
    notes += [
        "As share of cost: bills saved over its life as a share of what it cost.",
        "Over 100% means it pays for itself. It is not a yearly return.",
        "The total stops counting each measure when it wears out, and replaces nothing.",
    ]
    return notes


def table(rows, totals, explain):
    """Lay out the rows, leaving out the columns the short report doesn't need."""
    headings = [["", *(c[0] for c in COLUMNS)], ["Measure", *(c[1] for c in COLUMNS)]]
    name_width = max(len(row[0]) for row in [*headings, *rows, *totals])

    def line(cells):
        text = f"{cells[0]:<{name_width}}"
        for cell, (_, _, width, in_short_report) in zip(cells[1:], COLUMNS):
            if explain or in_short_report:
                text += f"{cell:>{width}}"
        return text

    rule = "-" * len(line(headings[0]))
    lines = [*map(line, headings), rule, *map(line, rows), rule, *map(line, totals)]
    return [text.rstrip() for text in lines]


def compare(best, greedy):
    gap = best.co2_saved - greedy.co2_saved
    if gap < 0.5:
        return "Buying the most CO2 per £ first would save the same amount."
    return f"Buying the most CO2 per £ first would save {gap:,.0f} kg a year less."


def compare_cautious(plan, best):
    """Say if another plan would save more CO2 on the lower savings."""
    gap = best.co2_saved - plan.co2_saved
    if gap < 0.5:
        return "With these lower savings it is still the best plan for CO2."
    names = ", ".join(m.name for m in best.measures)
    if best.bill_saved < 0:
        bills = f"add {pounds(-best.bill_saved)} a year to bills"
    else:
        bills = f"cut bills by {pounds(best.bill_saved)} a year"
    return (
        f"With these lower savings, another plan would save {kg(gap)} more CO2 a year:\n"
        f"{names}. It would cost {pounds(best.cost)} and {bills}."
    )


def kg(amount):
    return f"{round(amount):,} kg"


def pounds(amount):
    if amount is None:
        return "-"
    amount = round(amount)
    return f"-£{-amount:,}" if amount < 0 else f"£{amount:,}"


def years(number):
    return "-" if number is None else f"{number:.1f} years"


def share(saved, cost):
    return "-" if cost == 0 else f"{saved / cost:,.0%}"
