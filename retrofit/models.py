"""The two things the planner works with: a Measure and a Plan."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Measure:
    """One home improvement, such as loft insulation."""

    name: str
    cost: float        # £, paid once
    co2_saved: float   # kg a year
    bill_saved: float  # £ a year (negative if bills go up)
    lifetime: float    # years
    type: str = "other"  # insulation, heating or other
    grant: float = 0     # £ towards the cost


@dataclass(frozen=True)
class Plan:
    """A combination of measures. Insulation leaves less gas for the others to save.

    Example: loft insulation saves 50% of the gas and wall insulation 20%. The
    walls save 20% of the half that is left, so together they save 60%, not 70%.
    A heat pump then replaces only the last 40%.
    """

    measures: tuple[Measure, ...]
    home_gas_co2: float  # kg a year before any measure

    @property
    def cost(self) -> float:
        """To the penny, because 750 * 1.1 comes out as 825.0000000000001."""
        return round(sum(m.cost for m in self.measures), 2)

    @property
    def gas_left(self) -> float:
        """Share of the home's gas still needed after insulation, from 1 to 0."""
        left = 1
        for m in self.measures:
            if m.type == "insulation":
                left *= 1 - m.co2_saved / self.home_gas_co2
        return left

    @property
    def co2_saved(self) -> float:
        """Rounded far below a gram, because equal plans can come out as 1760 and 1760.0000000000002."""
        return round(sum(m.co2_saved * self.share_kept(m) for m in self.measures), 6)

    @property
    def bill_saved(self) -> float:
        """Rounded for the same reason as co2_saved."""
        return round(sum(m.bill_saved * self.share_kept(m) for m in self.measures), 6)

    def share_kept(self, measure) -> float:
        """How much of its own saving a measure keeps inside this plan."""
        if measure.type == "heating":
            return self.gas_left
        if measure.type == "insulation" and measure.co2_saved > 0:
            alone = sum(m.co2_saved for m in self.measures if m.type == "insulation")
            return (1 - self.gas_left) * self.home_gas_co2 / alone
        return 1
