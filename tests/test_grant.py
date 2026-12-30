"""Tests for taking the heat pump grant off the cost.

The made-up home uses 10,000 kWh of gas a year. Working for each measure:

Heat pump, £12,000 with a £7,500 grant, lasts 15 years
    cost to the homeowner = 12,000 - 7,500 = £4,500
    electricity = 10,000 x 0.8 / 4 = 2,000 kWh
    CO2 = 10,000 x 0.2 - 2,000 x (0.14 + 0.01) = 2,000 - 300 = 1,700 kg
    bills = 10,000 x £0.10 - 2,000 x £0.20 = 1,000 - 400 = £600

Insulation, £3,000, saves 20% of the gas
    gas = 10,000 x 20 / 100 = 2,000 kWh
    CO2 = 2,000 x 0.2 = 400 kg

Solar panels, £6,000, 5 kW
    electricity = 5 x 8,760 x 0.1 = 4,380 kWh
    CO2 = 4,380 x 0.14 = 613.2, so 613 kg

Insulation and heat pump together
    insulation cuts 20% of the gas, so the heat pump keeps 80% of its savings
    CO2 = 400 + 1,700 x 0.8 = 400 + 1,360 = 1,760 kg
"""

import json
import re

import pytest

from retrofit.cli import main

MEASURES = ["Insulation", "Heat pump", "Solar panels"]


def make_config(folder, **heat_pump_changes):
    """Write the config files. A heat pump entry set to None is left out."""
    assumptions = {
        "gas_price": 0.10,
        "electricity_price": 0.20,
        "gas_co2": 0.2,
        "electricity_co2": 0.14,
        "grid_loss_co2": 0.01,
        "boiler_efficiency": 0.8,
        "heat_pump_efficiency": {"value": 4, "cautious": 3.2},
        "solar_load_factor": 0.1,
        "solar_value": 0.2,
    }
    heat_pump = {
        "name": "Heat pump",
        "type": "heating",
        "cost": 12000,
        "grant": 7500,
        "lifetime": 15,
    }
    heat_pump.update(heat_pump_changes)
    heat_pump = {key: value for key, value in heat_pump.items() if value is not None}
    insulation = {
        "name": "Insulation",
        "type": "insulation",
        "cost": 3000,
        "lifetime": 40,
        "gas_saved_percent": 20,
    }
    solar = {
        "name": "Solar panels",
        "type": "solar",
        "cost": 6000,
        "lifetime": 25,
        "solar_kw": 5,
    }
    home = {"gas_kwh": 10000, "measures": [insulation, heat_pump, solar]}
    (folder / "assumptions.json").write_text(json.dumps(assumptions), encoding="utf-8")
    (folder / "home.json").write_text(json.dumps(home), encoding="utf-8")
    return folder


def get_report(capsys, folder, budget, *options):
    """Run the planner and return what it prints."""
    code = main(["--budget", str(budget), "--config", str(folder), *options])
    printed = capsys.readouterr()
    assert code == 0, printed.err
    return printed.out


def find_rows(report, name):
    """Return the cells of every table row that starts with this name."""
    rows = [re.split(r"\s{2,}", line.strip()) for line in report.splitlines()]
    return [cells for cells in rows if cells[0].startswith(name) and len(cells) > 1]


def get_row(report, name):
    """Return the cells of the one table row that starts with this name."""
    rows = find_rows(report, name)
    assert len(rows) == 1, report
    return rows[0]


def chosen(report):
    """Return the names of the measures in the plan."""
    return [name for name in MEASURES if find_rows(report, name)]


def grant_lines(report):
    """Return the lines that start with 'Grant:'."""
    return [line for line in report.splitlines() if line.strip().startswith("Grant:")]


def test_report_shows_reduced_cost_and_grant(tmp_path, capsys):
    """The homeowner pays 12,000 - 7,500 = £4,500, and the report shows both parts.

    At £5,000 the heat pump (1,700 kg) beats insulation (400 kg).
    Both cost 4,500 + 3,000 = £7,500, which is too much. Left: 5,000 - 4,500 = £500.
    """
    report = get_report(capsys, make_config(tmp_path), 5000)

    assert chosen(report) == ["Heat pump"]
    assert get_row(report, "Heat pump")[1] == "£4,500"
    assert get_row(report, "Total")[1] == "£4,500"
    assert "£500 of your budget is left." in report
    lines = grant_lines(report)
    assert len(lines) == 1
    assert "£12,000" in lines[0]
    assert "£7,500" in lines[0]


def test_heat_pump_fits_at_exactly_the_reduced_cost(tmp_path, capsys):
    """12,000 - 7,500 = 4,500, so a £4,500 budget is just enough for the heat pump."""
    report = get_report(capsys, make_config(tmp_path), 4500)

    assert chosen(report) == ["Heat pump"]


def test_one_pound_short_means_no_heat_pump_and_no_grant_line(tmp_path, capsys):
    """£4,499 is £1 less than 12,000 - 7,500 = £4,500.

    Solar costs £6,000, so only insulation (£3,000) fits. It has no grant.
    """
    report = get_report(capsys, make_config(tmp_path), 4499)

    assert chosen(report) == ["Insulation"]
    assert grant_lines(report) == []


def test_grant_changes_the_best_plan(tmp_path, capsys):
    """At £8,000 the grant makes room for insulation and the heat pump.

    With the grant: 3,000 + 4,500 = £7,500, saving 400 + 1,700 x 0.8 = 1,760 kg.
    The heat pump alone saves 1,700 kg. Adding solar to either measure costs too much.
    Left: 8,000 - 7,500 = £500.

    Without it the heat pump is £12,000, too much. Insulation and solar are
    3,000 + 6,000 = £9,000, also too much. Solar alone (613 kg) beats
    insulation alone (400 kg). Left: 8,000 - 6,000 = £2,000.
    """
    folder = make_config(tmp_path)
    with_grant = get_report(capsys, folder, 8000)
    without_grant = get_report(capsys, folder, 8000, "--no-grant")

    assert chosen(with_grant) == ["Insulation", "Heat pump"]
    assert get_row(with_grant, "Total")[1:3] == ["£7,500", "1,760 kg"]
    assert "£500 of your budget is left." in with_grant

    assert chosen(without_grant) == ["Solar panels"]
    assert get_row(without_grant, "Total")[1:3] == ["£6,000", "613 kg"]
    assert "£2,000 of your budget is left." in without_grant


def test_no_grant_uses_the_full_price(tmp_path, capsys):
    """With --no-grant the heat pump costs the full £12,000.

    At £12,000 it saves 1,700 kg. Insulation and solar save 400 + 613 = 1,013 kg.
    """
    report = get_report(capsys, make_config(tmp_path), 12000, "--no-grant")

    assert chosen(report) == ["Heat pump"]
    assert get_row(report, "Heat pump")[1] == "£12,000"
    assert get_row(report, "Total")[1] == "£12,000"
    assert grant_lines(report) == []


def test_heat_pump_with_no_grant_entry_costs_the_full_price(tmp_path, capsys):
    """No "grant" entry means nothing comes off: 12,000 - 0 = £12,000."""
    folder = make_config(tmp_path, grant=None)
    report = get_report(capsys, folder, 12000)

    assert chosen(report) == ["Heat pump"]
    assert get_row(report, "Heat pump")[1] == "£12,000"
    assert grant_lines(report) == []


@pytest.mark.parametrize(
    "percent, price, cost",
    [("10", "£13,200", 5700), ("-20", "£9,600", 2100)],
)
def test_price_change_comes_before_the_grant(tmp_path, capsys, percent, price, cost):
    """The percentage changes the installer's price, then the fixed grant comes off.

    Up 10%: 12,000 x 1.10 = 13,200, then 13,200 - 7,500 = £5,700.
    Down 20%: 12,000 x 0.80 = 9,600, then 9,600 - 7,500 = £2,100.
    The wrong order would give 4,500 x 1.10 = £4,950 and 4,500 x 0.80 = £3,600.
    A budget of exactly the right cost buys the heat pump. £1 less does not.
    """
    folder = make_config(tmp_path)
    change = ["--change-cost", "Heat pump", percent]
    report = get_report(capsys, folder, cost, *change)
    one_pound_short = get_report(capsys, folder, cost - 1, *change)

    assert get_row(report, "Heat pump")[1] == f"£{cost:,}"
    assert price in grant_lines(report)[0]
    assert "£7,500" in grant_lines(report)[0]
    assert "Heat pump" not in chosen(one_pound_short)


def test_grant_never_takes_the_cost_below_zero(tmp_path, capsys):
    """Down 50%: 12,000 x 0.50 = £6,000, which is less than the £7,500 grant.

    6,000 - 7,500 would be -1,500, so the cost stops at £0.
    Insulation (£3,000) doesn't fit in £1,000, so all £1,000 is left.
    """
    folder = make_config(tmp_path)
    report = get_report(capsys, folder, 1000, "--change-cost", "Heat pump", "-50")

    assert chosen(report) == ["Heat pump"]
    assert get_row(report, "Heat pump")[1] == "£0"
    assert get_row(report, "Total")[1] == "£0"
    assert "£1,000 of your budget is left." in report


def test_payback_uses_the_reduced_cost(tmp_path, capsys):
    """The heat pump cuts bills by 1,000 - 400 = £600 a year and lasts 15 years.

    With the grant: 4,500 / 600 = 7.5 years.
    Without it: 12,000 / 600 = 20 years, after it wears out, so "-".
    """
    folder = make_config(tmp_path)
    with_grant = get_report(capsys, folder, 5000)
    without_grant = get_report(capsys, folder, 12000, "--no-grant")

    assert get_row(with_grant, "Heat pump")[3] == "£600"
    assert get_row(with_grant, "Heat pump")[5] == "7.5 years"
    assert get_row(without_grant, "Heat pump")[3] == "£600"
    assert get_row(without_grant, "Heat pump")[5] == "-"


def test_cautious_uses_the_reduced_cost(tmp_path, capsys):
    """Both totals use 12,000 - 7,500 = £4,500.

    Normal: bills fall by £600, so 4,500 / 600 = 7.5 years.
    Lower savings use a heat pump efficiency of 3.2:
        electricity = 10,000 x 0.8 / 3.2 = 2,500 kWh
        bills = 1,000 - 2,500 x 0.20 = 1,000 - 500 = £500
        payback = 4,500 / 500 = 9 years
    """
    report = get_report(capsys, make_config(tmp_path), 5000, "--cautious")
    lower = get_row(report, "Total, lower savings")
    normal = get_row(report, "Total, normal")

    assert lower[1] == "£4,500"
    assert "9.0 years" in lower
    assert normal[1] == "£4,500"
    assert "7.5 years" in normal
    assert len(grant_lines(report)) == 1


def test_note_says_likely_to_qualify(tmp_path, capsys):
    """The note must not promise the grant, and must say where it applies.

    At £5,000 the plan is the heat pump at 12,000 - 7,500 = £4,500.
    """
    report = " ".join(get_report(capsys, make_config(tmp_path), 5000).split())

    assert "likely to qualify" in report
    assert "you qualify" not in report.lower()
    assert "England" in report
    assert "Wales" in report


@pytest.mark.parametrize("grant", [-1, "lots"])
def test_bad_grant_is_refused(tmp_path, capsys, grant):
    """A grant below £0, or one that isn't a number, is a bad config. No sum needed."""
    folder = make_config(tmp_path, grant=grant)
    code = main(["--budget", "5000", "--config", str(folder)])

    assert code == 1
    assert capsys.readouterr().err.startswith("Error:")
