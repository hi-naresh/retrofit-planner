"""Read the assumptions in config/ and work out what each measure saves."""

import json
from pathlib import Path

from retrofit.models import Measure

CONFIG = Path(__file__).parent.parent / "config"
HOURS_A_YEAR = 8760

# A number outside its limits is almost certainly a typo, such as 83 for 0.83.
LIMITS = {
    "gas_price": (0, 2),
    "electricity_price": (0, 2),
    "gas_co2": (0, 1),
    "electricity_co2": (0, 1),
    "grid_loss_co2": (0, 1),
    "boiler_efficiency": (0.5, 1),
    "heat_pump_efficiency": (1, 7),
    "solar_load_factor": (0, 0.3),
    "solar_value": (0, 1),
}


def load_config(folder=CONFIG, cautious=False):
    """Return the home's measures and its gas emissions in kg a year."""
    shared = read_json(folder / "assumptions.json", cautious)
    assume = {key: number(shared, key, *limits) for key, limits in LIMITS.items()}

    home = read_json(folder / "home.json", cautious)
    gas_kwh = number(home, "gas_kwh", 1, 1_000_000)
    if not home.get("measures"):
        raise ValueError("home.json has no measures")
    measures = []
    for row in home["measures"]:
        try:
            measure = build(row, gas_kwh, assume)
            check_fits(measure, measures)
        except ValueError as error:
            raise ValueError(f"{row.get('name')}: {error}") from None
        measures.append(measure)
    home_gas_co2 = round(gas_kwh * assume["gas_co2"])
    check_possible(measures, home_gas_co2)
    return measures, home_gas_co2


def build(row, gas_kwh, assume):
    """Turn one measure from the file into a Measure, with its savings worked out.

    Savings are rounded to whole kg and £. The inputs aren't more exact than that.
    """
    if not row.get("name"):
        raise ValueError("the measure has no name")
    kind = row.get("type")
    if kind not in RULES:
        raise ValueError(f"type is not one of {', '.join(RULES)}: {kind!r}")
    co2_saved, bill_saved = RULES[kind](row, gas_kwh, assume)
    return Measure(
        name=row["name"],
        cost=number(row, "cost", 0, 1_000_000),
        co2_saved=round(co2_saved),
        bill_saved=round(bill_saved),
        lifetime=number(row, "lifetime", 1, 100),
        type="other" if kind == "solar" else kind,
    )


def insulation(row, gas_kwh, assume):
    """Example: 10% of 10,000 kWh is 1,000 kWh of gas not burned."""
    saved = gas_kwh * number(row, "gas_saved_percent", 0, 100) / 100
    return saved * assume["gas_co2"], saved * assume["gas_price"]


def heat_pump(row, gas_kwh, assume):
    """All the gas is avoided, but electricity is used instead."""
    heat = gas_kwh * assume["boiler_efficiency"]
    electricity = heat / assume["heat_pump_efficiency"]
    electricity_co2 = assume["electricity_co2"] + assume["grid_loss_co2"]
    return (
        gas_kwh * assume["gas_co2"] - electricity * electricity_co2,
        gas_kwh * assume["gas_price"] - electricity * assume["electricity_price"],
    )


def solar(row, gas_kwh, assume):
    """Panels rarely run at full power: the load factor is their average share of it."""
    made = number(row, "solar_kw", 0, 100) * HOURS_A_YEAR * assume["solar_load_factor"]
    return made * assume["electricity_co2"], made * assume["solar_value"]


RULES = {"insulation": insulation, "heating": heat_pump, "solar": solar}


def check_fits(measure, others):
    """Raise ValueError if this measure can't be used alongside the others."""
    if measure.name in [m.name for m in others]:
        raise ValueError(f"duplicate name: {measure.name}")
    if measure.type == "heating" and "heating" in [m.type for m in others]:
        raise ValueError("only one heating measure is supported")


def check_possible(measures, home_gas_co2):
    """Raise ValueError if insulation or heating would save more gas than the home burns."""
    for kind in ("insulation", "heating"):
        saved = sum(m.co2_saved for m in measures if m.type == kind)
        if saved > home_gas_co2:
            raise ValueError(
                f"{kind} saves {saved:,.0f} kg a year, but the home's gas "
                f"only emits {home_gas_co2:,.0f} kg"
            )


def number(content, key, low, high):
    """Read a number written as 5 or as {"value": 5, ...}, and check its limits."""
    found = content.get(key)
    if isinstance(found, dict):
        found = found.get("value")
    if type(found) not in (int, float) or not low <= found <= high:
        raise ValueError(f"{key} must be a number from {low:,} to {high:,}, not {found!r}")
    return found


def read_json(path, cautious=False):
    """Read a file. If cautious, use the cautious number wherever there is one."""

    def choose(found):
        return found["cautious"] if cautious and "cautious" in found else found

    try:
        return json.loads(path.read_text(encoding="utf-8"), object_hook=choose)
    except json.JSONDecodeError as error:
        raise ValueError(f"{path.name} is not valid JSON: {error}") from None
