"""The order of the rows. The plan itself is tested elsewhere."""

import pytest

from retrofit.models import Measure, Plan
from retrofit.report import report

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
