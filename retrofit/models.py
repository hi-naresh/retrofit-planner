"""The two things the planner works with: a Measure and a Plan."""

from dataclasses import dataclass


TYPES = ("insulation", "heating", "other")


@dataclass(frozen=True)
class Measure:
    """One home improvement, such as loft insulation."""

    name: str
    cost: float        # £, paid once
    co2_saved: float   # kg a year
    bill_saved: float  # £ a year (negative if bills go up)
    lifetime: float    # years
    type: str = "other"  # one of TYPES


@dataclass(frozen=True)
class Plan:
    """A combination of measures. Savings are simply added together."""

    measures: tuple[Measure, ...] = ()

    @property
    def cost(self) -> float:
        return sum(m.cost for m in self.measures)

    @property
    def co2_saved(self) -> float:
        return sum(m.co2_saved for m in self.measures)

    @property
    def bill_saved(self) -> float:
        return sum(m.bill_saved for m in self.measures)
