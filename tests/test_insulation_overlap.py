"""Insulation measures overlap: each one only saves gas the others have left."""

import json
import re

import pytest

from retrofit.cli import main
from retrofit.config import load_config
from retrofit.planner import best_plan

# The example home burns 20,000 kWh of gas a year.
#   All its gas:       20,000 x 0.2 = 4,000 kg and 20,000 x 0.10 = £2,000
#   Heat pump, per kWh of gas replaced:
#     electricity      1 x 0.8 / 4 = 0.2 kWh
#     CO2 saved        0.2 - 0.2 x (0.2 + 0.05) = 0.15 kg
#     bill saved       0.10 - 0.2 x 0.25 = £0.05
#   Solar, 5 kW:       5 x 8,760 x 0.1 = 4,380 kWh
#                      4,380 x 0.2 = 876 kg and 4,380 x 0.15 = £657
GAS_KWH = 20000
ASSUMPTIONS = {
    "gas_price": 0.10,
    "electricity_price": 0.25,
    "gas_co2": 0.2,
    "electricity_co2": 0.2,
    "grid_loss_co2": 0.05,
    "boiler_efficiency": 0.8,
    "heat_pump_efficiency": 4,
    "solar_load_factor": 0.1,
    "solar_value": 0.15,
}
HEAT_PUMP = {"name": "Heat pump", "type": "heating", "cost": 8000, "lifetime": 20}
SOLAR = {"name": "Solar", "type": "solar", "cost": 2000, "lifetime": 25, "solar_kw": 5}


def insulation(name, percent, cost=2000):
    return {
        "name": name,
        "type": "insulation",
        "cost": cost,
        "lifetime": 40,
        "gas_saved_percent": percent,
    }


def write_home(folder, measures):
    """Write the two JSON files for the example home."""
    home = {"gas_kwh": GAS_KWH, "measures": measures}
    (folder / "assumptions.json").write_text(json.dumps(ASSUMPTIONS))
    (folder / "home.json").write_text(json.dumps(home))


def plan_for(folder, measures, budget=100000):
    """Return the best plan. The default budget is enough to buy everything."""
    write_home(folder, measures)
    loaded_measures, home_gas_co2 = load_config(folder)
    return best_plan(loaded_measures, budget, home_gas_co2)


def names(plan):
    return sorted(measure.name for measure in plan.measures)


def read_row(report, name):
    """Return (CO2, bills) from the report row that starts with this name."""
    for line in report.replace("−", "-").splitlines():
        # The CO2 column looks like 1,144 kg. The next £ amount is the bills.
        found = re.search(r"(-?[\d,]+) kg.*?(-?£-?[\d,]+)", line)
        if line.strip().startswith(name) and found:
            co2 = int(found.group(1).replace(",", ""))
            bills = int(found.group(2).replace("£", "").replace(",", ""))
            return co2, bills
    return None


def test_two_insulation_measures(tmp_path):
    """Loft saves 50%, walls save 20% of what is left.

    Gas left: 20,000 x 0.5 x 0.8 = 8,000, so 12,000 kWh is saved.
    CO2: 12,000 x 0.2 = 2,400 kg. Bills: 12,000 x 0.10 = £1,200.
    """
    plan = plan_for(tmp_path, [insulation("Loft", 50), insulation("Walls", 20)])

    assert names(plan) == ["Loft", "Walls"]
    assert plan.co2_saved == pytest.approx(2400)
    assert plan.bill_saved == pytest.approx(1200)


def test_three_insulation_measures(tmp_path):
    """Loft 50%, walls 20%, floor 10%.

    Gas left: 20,000 x 0.5 x 0.8 x 0.9 = 7,200, so 12,800 kWh is saved.
    CO2: 12,800 x 0.2 = 2,560 kg. Bills: 12,800 x 0.10 = £1,280.
    """
    measures = [
        insulation("Loft", 50),
        insulation("Walls", 20),
        insulation("Floor", 10),
    ]
    plan = plan_for(tmp_path, measures)

    assert names(plan) == ["Floor", "Loft", "Walls"]
    assert plan.co2_saved == pytest.approx(2560)
    assert plan.bill_saved == pytest.approx(1280)


def test_two_insulation_measures_and_a_heat_pump(tmp_path):
    """The heat pump replaces only the gas left after loft 50% and walls 20%.

    Insulation saves 12,000 kWh: 2,400 kg and £1,200. Gas left: 8,000 kWh.
    Heat pump: 8,000 x 0.15 = 1,200 kg and 8,000 x 0.05 = £400.
    Total: 2,400 + 1,200 = 3,600 kg and 1,200 + 400 = £1,600.
    """
    measures = [insulation("Loft", 50), insulation("Walls", 20), HEAT_PUMP]
    plan = plan_for(tmp_path, measures)

    assert names(plan) == ["Heat pump", "Loft", "Walls"]
    assert plan.co2_saved == pytest.approx(3600)
    assert plan.bill_saved == pytest.approx(1600)


def test_listing_order_makes_no_difference(tmp_path):
    """The same three measures give 3,600 kg and £1,600 in any order.

    Gas left: 20,000 x 0.5 x 0.8 = 20,000 x 0.8 x 0.5 = 8,000 kWh.
    Total: 2,400 + 1,200 = 3,600 kg and 1,200 + 400 = £1,600.
    """
    loft = insulation("Loft", 50)
    walls = insulation("Walls", 20)
    orders = [
        [walls, loft, HEAT_PUMP],
        [HEAT_PUMP, loft, walls],
        [walls, HEAT_PUMP, loft],
    ]

    for measures in orders:
        plan = plan_for(tmp_path, measures)
        assert names(plan) == ["Heat pump", "Loft", "Walls"]
        assert plan.co2_saved == pytest.approx(3600)
        assert plan.bill_saved == pytest.approx(1600)


def test_insulation_never_saves_more_gas_than_the_home_burns(tmp_path):
    """Four measures of 50% add up to 200%, but some gas is always left.

    Gas left: 20,000 x 0.5 x 0.5 x 0.5 x 0.5 = 1,250, so 18,750 is saved.
    CO2: 18,750 x 0.2 = 3,750 kg, below the home's 4,000 kg.
    Bills: 18,750 x 0.10 = £1,875, below the home's £2,000.
    """
    measures = [
        insulation("Loft", 50),
        insulation("Walls", 50),
        insulation("Floor", 50),
        insulation("Windows", 50),
    ]
    plan = plan_for(tmp_path, measures)

    assert names(plan) == ["Floor", "Loft", "Walls", "Windows"]
    assert plan.co2_saved == pytest.approx(3750)
    assert plan.bill_saved == pytest.approx(1875)


def test_best_plan_allows_for_the_overlap(tmp_path):
    """Each measure costs £2,000, so a £4,000 budget buys two of the three.

    Loft 50% + walls 40%: gas left 20,000 x 0.5 x 0.6 = 6,000, saved 14,000.
        14,000 x 0.2 = 2,800 kg.
        (Adding 50% + 40% = 90% would wrongly give 18,000 x 0.2 = 3,600 kg.)
    Loft + solar: 2,000 + 876 = 2,876 kg. This is the best.
    Walls + solar: 1,600 + 876 = 2,476 kg.
    Bills for loft + solar: 1,000 + 657 = £1,657.
    """
    measures = [insulation("Loft", 50), insulation("Walls", 40), SOLAR]
    plan = plan_for(tmp_path, measures, budget=4000)

    assert names(plan) == ["Loft", "Solar"]
    assert plan.cost == pytest.approx(4000)
    assert plan.co2_saved == pytest.approx(2876)
    assert plan.bill_saved == pytest.approx(1657)


def test_report_adds_up_with_two_insulation_measures(tmp_path, capsys):
    """The rows add up to the Total: 2,400 kg and £1,200.

    Alone: loft 2,000 kg and £1,000, walls 800 kg and £400.
    Together 12,000 kWh is saved: 2,400 kg and £1,200.
    So the overlap is 2,400 - 2,800 = -400 kg and 1,200 - 1,400 = -£200.
    """
    write_home(tmp_path, [insulation("Loft", 50), insulation("Walls", 20)])

    assert main(["--budget", "100000", "--config", str(tmp_path)]) == 0
    report = capsys.readouterr().out
    loft = read_row(report, "Loft")
    walls = read_row(report, "Walls")
    overlap = read_row(report, "Overlap") or (0, 0)

    assert read_row(report, "Total") == (2400, 1200)
    assert loft[0] + walls[0] + overlap[0] == 2400
    assert loft[1] + walls[1] + overlap[1] == 1200


def test_report_adds_up_with_a_heat_pump_too(tmp_path, capsys):
    """The rows add up to the Total: 3,600 kg and £1,600.

    Alone: loft 2,000 kg and £1,000, walls 800 kg and £400,
    heat pump 20,000 x 0.15 = 3,000 kg and 20,000 x 0.05 = £1,000.
    Together: 2,400 + 1,200 = 3,600 kg and 1,200 + 400 = £1,600.
    So the overlap is 3,600 - 5,800 = -2,200 kg and 1,600 - 2,400 = -£800.
    """
    measures = [insulation("Loft", 50), insulation("Walls", 20), HEAT_PUMP]
    write_home(tmp_path, measures)

    assert main(["--budget", "100000", "--config", str(tmp_path)]) == 0
    report = capsys.readouterr().out
    loft = read_row(report, "Loft")
    walls = read_row(report, "Walls")
    heat_pump = read_row(report, "Heat pump")
    overlap = read_row(report, "Overlap") or (0, 0)

    assert read_row(report, "Total") == (3600, 1600)
    assert loft[0] + walls[0] + heat_pump[0] + overlap[0] == 3600
    assert loft[1] + walls[1] + heat_pump[1] + overlap[1] == 1600


def test_one_insulation_measure_alone(tmp_path):
    """With nothing to overlap, the loft saves its full 50%.

    Gas saved: 20,000 x 0.5 = 10,000 kWh.
    CO2: 10,000 x 0.2 = 2,000 kg. Bills: 10,000 x 0.10 = £1,000.
    """
    plan = plan_for(tmp_path, [insulation("Loft", 50)])

    assert names(plan) == ["Loft"]
    assert plan.co2_saved == pytest.approx(2000)
    assert plan.bill_saved == pytest.approx(1000)


def test_one_insulation_measure_with_solar(tmp_path):
    """Solar does not touch the gas, so the two savings simply add.

    CO2: 2,000 + 876 = 2,876 kg. Bills: 1,000 + 657 = £1,657.
    """
    plan = plan_for(tmp_path, [insulation("Loft", 50), SOLAR])

    assert names(plan) == ["Loft", "Solar"]
    assert plan.co2_saved == pytest.approx(2876)
    assert plan.bill_saved == pytest.approx(1657)


def test_cheaper_plan_wins_when_two_measures_match_one(tmp_path):
    """Loft 20% and walls 30% leave 0.8 x 0.7 = 56%, so they save 44%, like the one measure.

    Either way 20,000 x 0.44 x 0.2 = 1,760 kg is saved. £1,400 beats 1,000 + 500 = £1,500.
    """
    measures = [
        insulation("One measure", 44, cost=1400),
        insulation("Loft", 20, cost=1000),
        insulation("Walls", 30, cost=500),
    ]
    plan = plan_for(tmp_path, measures, budget=1500)

    assert names(plan) == ["One measure"]
    assert plan.co2_saved == pytest.approx(1760)
