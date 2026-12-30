"""The order of the rows, and the timeline. The plan itself is tested elsewhere."""

import pytest

from retrofit.models import Measure, Plan
from retrofit.report import report, timeline

# Pays back in 10 years, 5 years, never (75% recovered) and never (10% recovered).
SLOW = Measure("Slow", 3000, 450, 300, 40)
FAST = Measure("Fast", 500, 100, 100, 40)
MOST = Measure("Most of it", 4000, 200, 200, 15)
LITTLE = Measure("Little of it", 3000, 900, 20, 15)


@pytest.mark.parametrize(
    "sort, expected",
    [
        ("payback", ["Fast", "Slow", "Most of it", "Little of it"]),
        ("bills", ["Slow", "Most of it", "Fast", "Little of it"]),
        ("co2", ["Little of it", "Slow", "Most of it", "Fast"]),
    ],
)
def test_sort_changes_only_the_order_of_the_rows(sort, expected):
    plan = Plan((LITTLE, SLOW, MOST, FAST), 5000)
    output = report(plan, 12000, sort=sort)
    rows = [line[:12].strip() for line in output.splitlines()[5:9]]
    assert rows == expected
    assert sorted(output.splitlines()) == sorted(report(plan, 12000).splitlines())


@pytest.mark.parametrize(
    "measure, after_5_years, last_line",
    [
        (SLOW, ["£1,500", "50%", "£1,500"], "Fully paid back after 10.0 years."),
        (FAST, ["£500", "100%", "£0"], "Fully paid back after 5.0 years."),
        (LITTLE, ["£100", "3%", "£2,900"], "The plan wears out before it pays for itself."),
    ],
)
def test_timeline(measure, after_5_years, last_line):
    lines = timeline(Plan((measure,), 5000)).splitlines()
    assert lines[6].split()[3:] == after_5_years
    assert lines[-1] == last_line


def test_timeline_when_bills_go_up():
    """£20 a year more leaves nothing recovered, and more to recover than it cost."""
    line = timeline(Plan((Measure("Costly", 1000, 100, -20, 15),), 5000)).splitlines()[6]
    assert line.split()[3:] == ["-£100", "0%", "£1,100"]
