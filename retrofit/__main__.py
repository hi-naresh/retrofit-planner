"""Command line: python -m retrofit --budget 8000"""

import argparse
import math
import sys
from dataclasses import replace
from pathlib import Path

from retrofit.config import CONFIG, load_config
from retrofit.loader import check_possible, load_measures
from retrofit.metrics import cost_per_tonne, share_earned_back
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
    print(report(best, args.budget))
    print()
    print(compare(best, greedy_plan(measures, args.budget, home_gas_co2)))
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


def report(plan, budget):
    if not plan.measures:
        return f"No measure fits a budget of £{budget:,.0f}."

    width = max(len(name) for name in ["Measure", *(m.name for m in plan.measures)])
    header = [
        table_row(width, "", "", "CO2 reduced", "Bills cut", "", "Cost earned", "Cost per"),
        table_row(width, "Measure", "Cost", "per year", "per year", "Lasts", "back", "tonne"),
    ]
    line = "-" * len(header[0])
    rows = [
        table_row(
            width,
            m.name,
            pounds(m.cost),
            kg(m.co2_saved),
            pounds(m.bill_saved),
            f"{m.lifetime:g} years",
            percent(share_earned_back(m)),
            pounds(cost_per_tonne(m)),
        )
        for m in plan.measures
    ]
    about_overlap = overlap_notes(plan)
    if about_overlap:
        # From the printed figures, so that the rows always add up to the total.
        co2_overlap = round(plan.co2_saved) - sum(round(m.co2_saved) for m in plan.measures)
        bill_overlap = round(plan.bill_saved) - sum(round(m.bill_saved) for m in plan.measures)
        rows.append(table_row(width, "Overlap", "", kg(co2_overlap), pounds(bill_overlap)))
    total = table_row(
        width, "Total", pounds(plan.cost), kg(plan.co2_saved), pounds(plan.bill_saved)
    )

    notes = [f"{pounds(budget - plan.cost)} of your budget is left."]
    notes += about_overlap
    notes += [
        '"Cost earned back" is how much of the cost lower bills repay before the measure',
        "wears out, at today's prices. Over 100% means it pays for itself.",
    ]

    return "\n".join(
        [f"Best plan for £{budget:,.0f}", "", *header, line, *rows, line, total, "", *notes]
    )


def overlap_notes(plan):
    heating = next((m for m in plan.measures if m.type == "heating"), None)
    if heating is None or plan.gas_left == 1:
        return []
    notes = [
        "Each row shows the measure on its own. Overlap: insulation leaves less gas",
        "for the heat pump to replace, so their savings can't simply be added.",
    ]
    in_plan = cost_per_tonne(replace(heating, co2_saved=heating.co2_saved * plan.gas_left))
    if in_plan is not None:
        notes.append(
            f"With the overlap counted, the heat pump costs about {pounds(in_plan)} per tonne, "
            f"not {pounds(cost_per_tonne(heating))}."
        )
    return notes


def table_row(width, name, cost, co2, bills, lasts="", earned="", tonne=""):
    row = f"{name:<{width}}{cost:>9}{co2:>13}{bills:>11}{lasts:>10}{earned:>13}{tonne:>11}"
    return row.rstrip()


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


def percent(share):
    return "-" if share is None else f"{share:,.0%}"


if __name__ == "__main__":
    sys.exit(main())
