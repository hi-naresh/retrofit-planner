"""Insulation leaves less gas, so a heat pump saves less. Expected values are worked by hand."""

import pytest

from retrofit.config import load_config
from retrofit.models import Measure, Plan
from retrofit.planner import best_plan, greedy_plan

HOME_GAS_CO2 = 1823  # 10,000 kWh of gas × 0.18231 kg per kWh
HALF = Measure("Half the gas", 100, HOME_GAS_CO2 / 2, 50, 40, "insulation")
PUMP = Measure("Heat pump", 1000, 1000, 20, 15, "heating")
SOLAR = Measure("Solar", 500, 300, 100, 25, "other")


def real_plan(budget, choose=best_plan):
    measures, home_gas_co2 = load_config()
    return choose(measures, budget, home_gas_co2)


def names(plan):
    return {m.name for m in plan.measures}


def test_heat_pump_alone_keeps_its_full_saving():
    assert Plan((PUMP,), HOME_GAS_CO2).co2_saved == 1000


def test_halving_the_gas_halves_the_heat_pump_saving():
    plan = Plan((HALF, PUMP), HOME_GAS_CO2)
    assert plan.co2_saved == pytest.approx(HOME_GAS_CO2 / 2 + 500)
    assert plan.bill_saved == pytest.approx(50 + 10)


def test_order_does_not_matter():
    one, other = Plan((PUMP, HALF), HOME_GAS_CO2), Plan((HALF, PUMP), HOME_GAS_CO2)
    assert one.co2_saved == pytest.approx(other.co2_saved)


def test_solar_does_not_overlap():
    assert Plan((HALF, SOLAR), HOME_GAS_CO2).co2_saved == pytest.approx(HOME_GAS_CO2 / 2 + 300)


def test_heat_pump_saves_nothing_when_no_gas_is_left():
    everything = Measure("All the gas", 100, HOME_GAS_CO2, 50, 40, "insulation")
    assert Plan((everything, PUMP), HOME_GAS_CO2).co2_saved == pytest.approx(HOME_GAS_CO2)


def test_overlap_changes_the_best_plan_at_15000():
    """Simply adding picks all the insulation and solar, for 1,665 kg. It really saves 1,443.

    Loft saves 23.84% of 10,000 kWh, leaving 7,616. Walls save 25.09% of that, leaving 5,705.
    The 4,295 kWh saved is 783 kg. The heat pump saves 57.05% of its 1,396 kg: 796 kg.
    """
    plan = real_plan(15000)
    assert names(plan) == {"Loft insulation", "Cavity wall insulation", "Air source heat pump"}
    assert plan.co2_saved == pytest.approx(1579, abs=1)


def test_greedy_loses_on_the_real_data_at_20000():
    plan = real_plan(20000)
    assert names(plan) == {"Draught-proofing", "Air source heat pump", "Solar panels"}
    assert plan.co2_saved > real_plan(20000, greedy_plan).co2_saved
