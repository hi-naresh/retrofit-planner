"""Command line: python -m retrofit --budget 8000"""

import argparse
import math
import sys
from dataclasses import replace
from pathlib import Path

from retrofit.config import CONFIG, load_config
from retrofit.loader import check_possible, load_measures
from retrofit.metrics import (
    cost_per_tonne,
    payback_years,
    plan_payback_years,
    plan_share_earned_back,
    share_earned_back,
)
from retrofit.planner import best_plan, change_cost, greedy_plan


def main(argv=None):
    args = parse_args(argv)

    try:
        measures, home_gas_co2 = load_config(args.config)
        skipped = []
        if args.data:
            loaded = load_measures(args.data)
            measures, skipped = loaded.measures, loaded.skipped
        check_possible(measures, home_gas_co2)
        if args.change_cost:
            name, percent = args.change_cost
            measures = change_cost(measures, name, parse_percent(percent))
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    for line, reason in skipped:
        print(f"Skipped line {line}: {reason}")

    best = best_plan(measures, args.budget, home_gas_co2)
    print(report(best, args.budget, args.explain))
    if args.explain:
        print()
        print(compare(best, greedy_plan(measures, args.budget, home_gas_co2)))
    elif best.measures:
        print()
        print("For more, add --explain")
    return 0


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="retrofit",
        description="Find the home improvements that cut the most CO2 within a budget.",
    )
    parser.add_argument("--budget", type=budget, required=True, help="pounds, such as 8000")
    parser.add_argument("--config", type=Path, default=CONFIG, help="folder of assumptions")
    parser.add_argument("--data", help="CSV file of measures, instead of the config's")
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
    ("Cost earned", "back", 13, True),
    ("Cost per", "tonne", 11, False),
]


def report(plan, budget, explain=False):
    if not plan.measures:
        return f"No measure fits a budget of £{budget:,.0f}."

    rows = [
        [
            m.name,
            pounds(m.cost),
            kg(m.co2_saved),
            pounds(m.bill_saved),
            f"{m.lifetime:g} years",
            years(payback_years(m)),
            percent(share_earned_back(m)),
            pounds(cost_per_tonne(m)),
        ]
        for m in plan.measures
    ]
    heating = next((m for m in plan.measures if m.type == "heating"), None)
    has_overlap = heating is not None and plan.gas_left < 1
    if has_overlap:
        # From the printed figures, so that the rows always add up to the total.
        co2_overlap = round(plan.co2_saved) - sum(round(m.co2_saved) for m in plan.measures)
        bill_overlap = round(plan.bill_saved) - sum(round(m.bill_saved) for m in plan.measures)
        rows.append(["Overlap", "", kg(co2_overlap), pounds(bill_overlap), "", "", "", ""])
    plan_payback = plan_payback_years(plan)
    total = [
        "Total",
        pounds(plan.cost),
        kg(plan.co2_saved),
        pounds(plan.bill_saved),
        "",
        years(plan_payback),
        percent(plan_share_earned_back(plan)),
        "",
    ]

    notes = [f"{pounds(budget - plan.cost)} of your budget is left."]
    if explain:
        notes += full_notes(plan, heating if has_overlap else None)
    else:
        if has_overlap:
            notes.append("Overlap: insulation leaves less gas for the heat pump to replace.")
        notes.append("Cost earned back: how much lower bills repay before it wears out.")
    if None in [plan_payback, *(payback_years(m) for m in plan.measures)]:
        notes.append("A dash means it wears out before it pays for itself.")

    title = f"Best plan for £{budget:,.0f}"
    return "\n".join([title, "", *table(rows, total, explain), "", *notes])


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
        '"Cost earned back" is how much of the cost lower bills repay before the measure',
        "wears out, at today's prices. Over 100% means it pays for itself.",
        "The total stops counting each measure when it wears out, and replaces nothing.",
    ]
    return notes


def table(rows, total, explain):
    """Lay out the rows, leaving out the columns the short report doesn't need."""
    headings = [["", *(c[0] for c in COLUMNS)], ["Measure", *(c[1] for c in COLUMNS)]]
    name_width = max(len(row[0]) for row in [*headings, *rows])

    def line(cells):
        text = f"{cells[0]:<{name_width}}"
        for cell, (_, _, width, in_short_report) in zip(cells[1:], COLUMNS):
            if explain or in_short_report:
                text += f"{cell:>{width}}"
        return text

    rule = "-" * len(line(headings[0]))
    lines = [*map(line, headings), rule, *map(line, rows), rule, line(total)]
    return [text.rstrip() for text in lines]


def compare(best, greedy):
    gap = best.co2_saved - greedy.co2_saved
    if gap < 0.5:
        return "Buying the most CO2 per £ first would save the same amount."
    return f"Buying the most CO2 per £ first would save {gap:,.0f} kg a year less."


def kg(amount):
    return f"{round(amount):,} kg"


def pounds(amount):
    if amount is None:
        return "-"
    amount = round(amount)
    return f"-£{-amount:,}" if amount < 0 else f"£{amount:,}"


def years(number):
    return "-" if number is None else f"{number:.1f} years"


def percent(share):
    return "-" if share is None else f"{share:,.0%}"


if __name__ == "__main__":
    sys.exit(main())
