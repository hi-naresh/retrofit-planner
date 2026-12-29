"""Command line: python -m retrofit --budget 8000"""

import argparse
import math
import sys
from pathlib import Path

from retrofit.config import CONFIG, load_config
from retrofit.loader import check_possible, load_measures
from retrofit.metrics import cost_per_tonne, lifetime_tonnes, payback_years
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

    lines = [
        f"Best plan for £{budget:,.0f}",
        "",
        f"{'Measure':<26}{'Cost':>9}{'CO2 alone':>13}{'Payback':>12}"
        f"{'Lifetime CO2':>15}{'£ per tonne':>13}",
    ]
    for m in plan.measures:
        lines.append(
            f"{m.name:<26}{pounds(m.cost):>9}{m.co2_saved:>10,.0f} kg"
            f"{years(payback_years(m.cost, m.bill_saved)):>12}"
            f"{lifetime_tonnes(m):>13.1f} t{pounds(cost_per_tonne(m)):>13}"
        )
    lines += [
        "",
        f"Total cost:       {pounds(plan.cost)} ({pounds(budget - plan.cost)} left)",
        f"CO2 saved:        {plan.co2_saved:,.0f} kg a year{overlap_note(plan)}",
        f"Bills cut by:     {pounds(plan.bill_saved)} a year",
        f"Payback:          {years(payback_years(plan.cost, plan.bill_saved))}",
    ]
    return "\n".join(lines)


def overlap_note(plan):
    overlap = plan.co2_if_added - plan.co2_saved
    if overlap < 0.5:
        return ""
    return f" (after taking off {overlap:,.0f} kg of overlap)"


def compare(best, greedy):
    gap = best.co2_saved - greedy.co2_saved
    if gap <= 0:
        return "Greedy check: picking by CO2 per £ saves the same amount."
    names = ", ".join(m.name for m in greedy.measures) or "nothing"
    return f"Greedy check: picking by CO2 per £ saves {gap:,.0f} kg a year less ({names})."


def pounds(amount):
    return "-" if amount is None else f"£{amount:,.0f}"


def years(number):
    return "never" if number is None else f"{number:,.1f} years"


if __name__ == "__main__":
    sys.exit(main())
