"""What each kind of measure saves in a year: (kg of CO2, £ off bills).

assume holds the prices, emissions and efficiencies from config/assumptions.json.
"""

HOURS_A_YEAR = 8760


def insulation(gas_kwh, saved_percent, assume):
    """Example: 10% of 10,000 kWh is 1,000 kWh of gas not burned."""
    saved = gas_kwh * saved_percent / 100
    return saved * assume["gas_co2"], saved * assume["gas_price"]


def heat_pump(gas_kwh, assume):
    """All the gas is avoided, but electricity is used instead."""
    heat = gas_kwh * assume["boiler_efficiency"]
    electricity = heat / assume["heat_pump_efficiency"]
    electricity_co2 = assume["electricity_co2"] + assume["grid_loss_co2"]
    return (
        gas_kwh * assume["gas_co2"] - electricity * electricity_co2,
        gas_kwh * assume["gas_price"] - electricity * assume["electricity_price"],
    )


def solar(solar_kw, assume):
    """Panels rarely run at full power: the load factor is their average share of it."""
    made = solar_kw * HOURS_A_YEAR * assume["solar_load_factor"]
    return made * assume["electricity_co2"], made * assume["solar_value"]
