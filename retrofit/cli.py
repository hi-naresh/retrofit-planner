"""Command line: read the options, run the planner and print the report."""

import argparse
import math
import sys
from pathlib import Path

from retrofit.config import CONFIG, load_config
from retrofit.planner import (
    GOALS,
    best_plan,
    change_cost,
    greedy_plan,
    same_measures,
    use_grants,
)
from retrofit.report import SORTS, compare, compare_cautious, report, timeline


def main(argv=None):
    args = parse_args(argv)

    try:
        measures, home_gas_co2 = load(args)
        lower = load(args, cautious=True) if args.cautious else None
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    best = best_plan(measures, args.budget, home_gas_co2, args.goal)
    if not best.measures:
        if args.goal == "bills":
            print(f"No measure within £{args.budget:,.0f} cuts your bills.")
        else:
            print(f"No measure fits a budget of £{args.budget:,.0f}.")
        return 0

    more = ""
    if lower:
        checked = same_measures(best, *lower)
        print(report(checked, args.budget, args.explain, best, args.sort, args.goal))
        lower_best = best_plan(lower[0], args.budget, lower[1], args.goal)
        more = compare_cautious(checked, lower_best, args.goal)
    else:
        other_goal = "bills" if args.goal == "co2" else "co2"
        other = best_plan(measures, args.budget, home_gas_co2, other_goal)
        print(report(best, args.budget, args.explain, None, args.sort, args.goal, other))
        if args.goal == "co2":
            more = compare(best, greedy_plan(measures, args.budget, home_gas_co2))
    if args.timeline:
        print()
        print(timeline(checked if lower else best, cautious=args.cautious))
    if not args.explain:
        more = "For more, add --explain"
    if more:
        print()
        print(more)
    return 0


def load(args, cautious=False):
    measures, home_gas_co2 = load_config(args.config, cautious)
    if args.change_cost:
        name, percent = args.change_cost
        measures = change_cost(measures, name, parse_percent(percent))
    return use_grants(measures, wanted=not args.no_grant), home_gas_co2


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="retrofit",
        description="Find the home improvements that cut the most CO2, or bills, within a budget.",
    )
    parser.add_argument("--budget", type=budget, required=True, help="pounds, such as 8000")
    parser.add_argument(
        "--goal", choices=GOALS, default="co2", help="what the plan should cut the most"
    )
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
    parser.add_argument(
        "--no-grant", action="store_true", help="plan without the heat pump grant"
    )
    parser.add_argument(
        "--sort", choices=SORTS, default="payback", help="which measures to list first"
    )
    parser.add_argument(
        "--timeline", action="store_true", help="show the money back after 2, 5 and 10 years"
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
