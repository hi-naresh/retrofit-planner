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
    """A combination of measures. Insulation leaves less gas for heating to save.

    Example: if insulation cuts the home's gas by half, a heat pump replaces
    only the other half, so it saves half of what it would save on its own.
    """

    measures: tuple[Measure, ...]
    home_gas_co2: float  # kg a year before any measure

    @property
    def cost(self) -> float:
        return sum(m.cost for m in self.measures)

    @property
    def gas_left(self) -> float:
        """Share of the home's gas still needed after insulation, from 1 to 0."""
        cut = sum(m.co2_saved for m in self.measures if m.type == "insulation")
        return max(0, 1 - cut / self.home_gas_co2)

    @property
    def co2_saved(self) -> float:
        return sum(m.co2_saved * self.share_kept(m) for m in self.measures)

    @property
    def co2_if_added(self) -> float:
        """What the total would be if savings didn't overlap."""
        return sum(m.co2_saved for m in self.measures)

    @property
    def bill_saved(self) -> float:
        return sum(m.bill_saved * self.share_kept(m) for m in self.measures)

    def share_kept(self, measure) -> float:
        """How much of its own saving a measure keeps inside this plan."""
        return self.gas_left if measure.type == "heating" else 1
