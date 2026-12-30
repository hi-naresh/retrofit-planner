"""Command line: python -m retrofit --budget 8000"""

import argparse
import math
import sys
from dataclasses import replace
from pathlib import Path

from retrofit.config import CONFIG, load_config
from retrofit.metrics import (
    cost_per_tonne,
    lifetime_bills,
    payback_years,
    plan_lifetime_bills,
    plan_payback_years,
)
from retrofit.planner import best_plan, change_cost, greedy_plan, same_measures


def main(argv=None):
    args = parse_args(argv)

    try:
        measures, home_gas_co2 = load(args)
        lower = load(args, cautious=True) if args.cautious else None
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    best = best_plan(measures, args.budget, home_gas_co2)
    if not best.measures:
        print(f"No measure fits a budget of £{args.budget:,.0f}.")
        return 0

    if lower:
        checked = same_measures(best, *lower)
        print(report(checked, args.budget, args.explain, normal=best))
        more = compare_cautious(checked, best_plan(lower[0], args.budget, lower[1]))
    else:
        print(report(best, args.budget, args.explain))
        more = compare(best, greedy_plan(measures, args.budget, home_gas_co2))
    print()
    print(more if args.explain else "For more, add --explain")
    return 0


def load(args, cautious=False):
    measures, home_gas_co2 = load_config(args.config, cautious)
    if args.change_cost:
        name, percent = args.change_cost
        measures = change_cost(measures, name, parse_percent(percent))
    return measures, home_gas_co2


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="retrofit",
        description="Find the home improvements that cut the most CO2 within a budget.",
    )
    parser.add_argument("--budget", type=budget, required=True, help="pounds, such as 8000")
    parser.add_argument("--config", type=Path, default=CONFIG, help="folder of assumptions")
    parser.add_argument(
        "--cautious", action="store_true", help="check the same plan with lower savings"
    )
    parser.add_argument(
        "--change-cost",
        nargs=2,
        metavar=("NAME", "PERCENT"),
        help='what-if: change one cost, such as "Air source heat pump" 20',
    )
    parser.add_argument("--explain", action="store_true", help="show every column and fuller notes")
    return parser.parse_args(argv)


def budget(text):
    number = float(text)
    if not math.isfinite(number) or number < 0:
        raise argparse.ArgumentTypeError("budget must be 0 or more")
    return number


def parse_percent(text):
    percent = float(text)
    if not math.isfinite(percent) or percent < -100:
        raise ValueError("cost change must be -100% or more")
    return percent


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


def report(plan, budget, explain=False, normal=None):
    """Describe a plan. With --cautious, normal is the same plan with its usual savings."""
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
        for m in plan.measures
    ]
    heating = next((m for m in plan.measures if m.type == "heating"), None)
    has_overlap = heating is not None and plan.gas_left < 1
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
        notes += full_notes(plan, heating if has_overlap else None)
    else:
        if has_overlap:
            notes.append("Overlap: insulation leaves less gas for the heat pump to replace.")
    notes += [
        "Bills saved over its life: energy bills you avoid until it wears out, at today's",
        "prices, before taking off the cost. It is money you don't spend, not money paid to you.",
    ]
    if None in [plan_payback_years(plan), *(payback_years(m) for m in plan.measures)]:
        notes.append("A dash means it wears out before it pays for itself.")
    if any(m.bill_saved < 0 for m in plan.measures):
        notes.append("A measure with a minus under Bills cut adds to your bills.")

    return "\n".join([title, "", *table(rows, totals, explain), "", *notes])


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


def full_notes(plan, overlapping):
    """The notes for --explain. overlapping is the heating measure that insulation affects."""
    notes = []
    if overlapping:
        notes += [
            "Each row shows the measure on its own. Overlap: insulation leaves less gas",
            "for the heat pump to replace, so their savings can't simply be added.",
        ]
        alone = cost_per_tonne(overlapping)
        in_plan = cost_per_tonne(
            replace(overlapping, co2_saved=overlapping.co2_saved * plan.gas_left)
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


if __name__ == "__main__":
    sys.exit(main())
