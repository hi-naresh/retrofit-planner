"""Each expected value is worked out by hand from round numbers."""

import pytest

from retrofit.savings import heat_pump, insulation, solar

ASSUME = {
    "gas_price": 0.1,
    "electricity_price": 0.25,
    "gas_co2": 0.2,
    "electricity_co2": 0.1,
    "grid_loss_co2": 0.02,
    "boiler_efficiency": 0.8,
    "heat_pump_efficiency": 4,
    "solar_load_factor": 0.1,
    "solar_value": 0.05,
}


def test_insulation():
    """10% of 10,000 kWh is 1,000 kWh: × 0.2 = 200 kg, and × £0.10 = £100."""
    assert insulation(10000, 10, ASSUME) == pytest.approx((200, 100))


def test_heat_pump():
    """10,000 kWh of gas gives 8,000 kWh of heat, which takes 2,000 kWh of electricity.

    CO2: 2,000 - 2,000 × 0.12 = 1,760 kg. Bills: £1,000 - 2,000 × £0.25 = £500.
    """
    assert heat_pump(10000, ASSUME) == pytest.approx((1760, 500))


def test_solar():
    """5 kW × 8,760 hours × 10% = 4,380 kWh: × 0.1 = 438 kg, and × £0.05 = £219."""
    assert solar(5, ASSUME) == pytest.approx((438, 219))
