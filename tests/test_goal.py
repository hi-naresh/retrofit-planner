"""Tests for --goal, which picks the plan that saves the most CO2 or cuts bills the most.

The sums use these numbers unless a test says otherwise:
  gas 10,000 kWh a year, £0.10 and 0.2 kg per kWh
  electricity £0.20 per kWh, and 0.14 + 0.01 = 0.15 kg per kWh for a heat pump
  boiler efficiency 0.8, heat pump efficiency 4
  solar: 1 kW makes 8,760 x 0.1 = 876 kWh, worth £0.20 and 0.14 kg per kWh

So 10% insulation saves 1,000 kWh of gas: 200 kg and £100.
"""

import json
import re

import pytest

from retrofit.cli import main

ASSUMPTIONS = {
    "gas_price": 0.10,
    "electricity_price": 0.20,
    "gas_co2": 0.2,
    "electricity_co2": 0.14,
    "grid_loss_co2": 0.01,
    "boiler_efficiency": 0.8,
    "heat_pump_efficiency": 4,
    "solar_load_factor": 0.1,
    "solar_value": 0.2,
}


def insulation(name, cost, percent):
    return {"name": name, "type": "insulation", "cost": cost, "lifetime": 40,
            "gas_saved_percent": percent}


def heat_pump(cost):
    return {"name": "Heat pump", "type": "heating", "cost": cost, "lifetime": 20}


def solar(cost, kw):
    return {"name": "Solar panels", "type": "solar", "cost": cost, "lifetime": 25,
            "solar_kw": kw}


def write_home(folder, measures, gas_kwh=10000, **changes):
    """Write the two config files. Named changes replace the usual assumptions."""
    home = {"gas_kwh": gas_kwh, "measures": measures}
    (folder / "home.json").write_text(json.dumps(home))
    (folder / "assumptions.json").write_text(json.dumps({**ASSUMPTIONS, **changes}))


def write_two_plan_home(folder):
    """Write a home where each goal has its own best plan for £6,500.

    Gas is 5,000 kWh and electricity is £0.30.
    Loft £1,000: 500 kWh of gas, 100 kg, £50.
    Solar £4,500: 2.5 x 876 = 2,190 kWh, 306.6 kg, £438.
    Heat pump £6,000: 5,000 x 0.8 / 4 = 1,000 kWh of electricity.
      CO2 1,000 - 150 = 850 kg, bills £500 - £300 = £200.

    Affordable plans:
      loft            £1,000   100 kg     £50
      solar           £4,500   306.6 kg   £438
      loft and solar  £5,500   406.6 kg   £488   cuts bills the most
      heat pump       £6,000   850 kg     £200   saves the most CO2
    The heat pump with loft is £7,000, and with solar £10,500: both too dear.
    """
    measures = [insulation("Loft insulation", 1000, 10), solar(4500, 2.5), heat_pump(6000)]
    write_home(folder, measures, gas_kwh=5000, electricity_price=0.30)


def run(folder, capsys, budget, *options):
    """Run the tool and return its report."""
    assert main(["--budget", str(budget), "--config", str(folder), *options]) == 0
    return capsys.readouterr().out


def one_line(report):
    """Turn every run of spaces and new lines into one space."""
    return " ".join(report.split())


def chosen(report):
    """Return the measures that have a row in the table."""
    names = ["Loft insulation", "Wall insulation", "Heat pump", "Solar panels"]
    return {name for name in names if re.search(rf"^{name}\s+£", report, re.MULTILINE)}


def total_row(report, label="Total"):
    """Return the one row that starts with this label, with single spaces."""
    rows = [one_line(line) for line in report.splitlines() if line.startswith(label)]
    assert len(rows) == 1
    return rows[0]


def test_bills_goal_picks_the_plan_that_cuts_bills_the_most(tmp_path, capsys):
    """Loft and solar win: £488 against £200 for the heat pump.

    The heat pump saves 850 - 407 = 443 kg more, but cuts bills by £488 - £200 = £288 less.
    """
    write_two_plan_home(tmp_path)
    report = run(tmp_path, capsys, 6500, "--goal", "bills")

    assert "Best plan for £6,500, to cut your bills the most" in report.splitlines()
    assert chosen(report) == {"Loft insulation", "Solar panels"}
    assert total_row(report).startswith("Total £5,500 407 kg £488 ")
    assert (
        "£1,000 of your budget is left. "
        "The plan that cuts the most CO2 costs £6,000. It saves 443 kg more CO2 a year, "
        "but cuts bills by £288 less. To see it, add --goal co2"
    ) in one_line(report)


def test_co2_goal_picks_the_plan_that_saves_the_most_co2(tmp_path, capsys):
    """The heat pump wins: 850 kg against 407 kg for loft and solar.

    Loft and solar cut bills by £288 more, but save 443 kg less.
    """
    write_two_plan_home(tmp_path)
    report = run(tmp_path, capsys, 6500, "--goal", "co2")

    assert "Best plan for £6,500" in report.splitlines()
    assert chosen(report) == {"Heat pump"}
    assert total_row(report).startswith("Total £6,000 850 kg £200 ")
    assert (
        "£500 of your budget is left. "
        "The plan that cuts your bills the most costs £5,500. It cuts bills by £288 more a year, "
        "but saves 443 kg less CO2. To see it, add --goal bills"
    ) in one_line(report)


def test_co2_is_the_default_goal(tmp_path, capsys):
    write_two_plan_home(tmp_path)
    assert run(tmp_path, capsys, 6500) == run(tmp_path, capsys, 6500, "--goal", "co2")


def test_differences_are_between_the_printed_totals(tmp_path, capsys):
    """The differences match the totals a reader can see, even when both were rounded.

    Electricity is £0.33 for the heat pump, and 0.15 + 0.015 = 0.165 kg per kWh.
    Loft 7%: 140 kg, £70. Walls 9%: 180 kg, £90. Solar 5 kW: 4,380 kWh, 657 kg, £876.
    Heat pump: 2,000 kWh of electricity, 2,000 - 330 = 1,670 kg, £1,000 - £660 = £340.

    Loft, walls and solar, £6,000, cut bills the most. 0.93 x 0.91 = 84.63% of the gas is left.
      307.4 + 657 = 964.4 kg (prints 964), £153.70 + £876 = £1,029.70 (prints £1,030)
    Walls and heat pump, £6,000, save the most CO2. 91% of the gas is left.
      180 + 1,670 x 0.91 = 1,699.7 kg (prints 1,700), £90 + £340 x 0.91 = £399.40 (prints £399)

    Printed: 1,700 - 964 = 736 kg, and £1,030 - £399 = £631.
    Without rounding first it would be 735.3 kg and £630.30, so 735 kg and £630.
    """
    write_home(tmp_path, [insulation("Loft insulation", 1000, 7),
                          insulation("Wall insulation", 1000, 9),
                          solar(4000, 5), heat_pump(5000)],
               electricity_price=0.33, electricity_co2=0.15, grid_loss_co2=0.015)
    report = run(tmp_path, capsys, 6000, "--goal", "bills")

    assert total_row(report).startswith("Total £6,000 964 kg £1,030 ")
    assert "It saves 736 kg more CO2 a year, but cuts bills by £631 less." in one_line(report)


def test_report_when_the_other_plan_cuts_bills_by_the_same(tmp_path, capsys):
    """Loft and solar both cut bills by £137. Loft saves 219 - 153 = 66 kg more.

    Loft £2,000: 12.5% of 8,760 = 1,095 kWh, £136.875, 219 kg.
    Solar £1,500: 8,760 x 0.125 = 1,095 kWh, £136.875, 153.3 kg. Only one fits in £3,000.
    """
    write_home(tmp_path, [insulation("Loft insulation", 2000, 12.5), solar(1500, 1)],
               gas_kwh=8760, gas_price=0.125, solar_value=0.125, solar_load_factor=0.125)
    bills = one_line(run(tmp_path, capsys, 3000, "--goal", "bills"))
    co2 = one_line(run(tmp_path, capsys, 3000, "--goal", "co2"))

    assert "It saves 66 kg more CO2 a year, and cuts bills by the same." in bills
    assert "It cuts bills by the same, but saves 66 kg less CO2." in co2


def test_report_when_the_other_plan_saves_the_same_co2(tmp_path, capsys):
    """Loft and solar both save 1,095 kWh x 0.2 = 219 kg.

    Loft £1,500: 1,095 x £0.125 = £136.875, prints £137.
    Solar £2,000: 1,095 x £0.20 = £219, which is £82 more.
    """
    write_home(tmp_path, [insulation("Loft insulation", 1500, 12.5), solar(2000, 1)],
               gas_kwh=8760, gas_price=0.125, solar_load_factor=0.125, electricity_co2=0.2)
    bills = one_line(run(tmp_path, capsys, 3000, "--goal", "bills"))
    co2 = one_line(run(tmp_path, capsys, 3000, "--goal", "co2"))

    assert "It saves the same CO2 a year, but cuts bills by £82 less." in bills
    assert "It cuts bills by £82 more a year, and saves the same CO2." in co2


def test_both_goals_can_pick_the_same_plan(tmp_path, capsys):
    """Only one measure fits in £1,500, and walls beat loft on both counts.

    Loft 10%: 200 kg, £100. Walls 20%: 400 kg, £200.
    """
    write_home(tmp_path, [insulation("Loft insulation", 1000, 10),
                          insulation("Wall insulation", 1200, 20)])
    bills = run(tmp_path, capsys, 1500, "--goal", "bills")
    co2 = run(tmp_path, capsys, 1500, "--goal", "co2")

    assert chosen(bills) == chosen(co2) == {"Wall insulation"}
    assert "£300 of your budget is left. This plan also cuts the most CO2." in one_line(bills)
    assert "£300 of your budget is left. This plan also cuts your bills the most." in one_line(co2)


@pytest.mark.parametrize("solar_first", [True, False])
def test_cheaper_plan_wins_when_bills_are_cut_by_the_same(tmp_path, capsys, solar_first):
    """Solar wins the tie because it is cheaper, even though loft saves more CO2.

    Gas is 8,760 kWh. Gas and solar are both worth £0.125 per kWh.
    Loft £2,000: 8,760 x 12.5% = 1,095 kWh, £136.875, 219 kg.
    Solar £1,500: 1 x 8,760 x 0.125 = 1,095 kWh, £136.875, 153.3 kg.
    Both together cost £3,500, over the £3,000 budget.
    """
    measures = [insulation("Loft insulation", 2000, 12.5), solar(1500, 1)]
    if solar_first:
        measures.reverse()
    write_home(tmp_path, measures, gas_kwh=8760,
               gas_price=0.125, solar_value=0.125, solar_load_factor=0.125)
    report = run(tmp_path, capsys, 3000, "--goal", "bills")

    assert chosen(report) == {"Solar panels"}


def test_bills_goal_allows_for_overlap(tmp_path, capsys):
    """Solar beats loft and walls once their overlap is counted.

    Loft £3,000 and walls £3,000 each save 40% of the gas they find.
    Together: 4,000 + 40% of the 6,000 left = 6,400 kWh, £640, 1,280 kg.
    Solar £6,000: 4 x 876 = 3,504 kWh, £700.80, 490.56 kg.

    Affordable plans for £6,500: loft £400, walls £400, loft and walls £640, solar £701.
    Simply adding loft and walls gives £800, which would wrongly beat solar.
    """
    write_home(tmp_path, [insulation("Loft insulation", 3000, 40),
                          insulation("Wall insulation", 3000, 40),
                          solar(6000, 4)])
    report = run(tmp_path, capsys, 6500, "--goal", "bills")

    assert chosen(report) == {"Solar panels"}
    assert total_row(report).startswith("Total £6,000 491 kg £701 ")


def test_heat_pump_that_raises_bills_is_left_out(tmp_path, capsys):
    """The bills goal leaves money unspent rather than raise bills.

    Electricity is £0.40 and the heat pump efficiency is 2.5. The budget is £8,000.
      loft           £1,000    200 kg   £100
      heat pump      £6,000    3,200 kWh of electricity
                               2,000 - 480 = 1,520 kg, £1,000 - £1,280 = -£280
      both           £7,000    9,000 kWh of gas left, 2,880 kWh of electricity
                               200 + 1,800 - 432 = 1,568 kg, £100 + £900 - £1,152 = -£152
    """
    write_home(tmp_path, [insulation("Loft insulation", 1000, 10), heat_pump(6000)],
               electricity_price=0.40, heat_pump_efficiency=2.5)
    bills = run(tmp_path, capsys, 8000, "--goal", "bills")
    co2 = run(tmp_path, capsys, 8000, "--goal", "co2")

    assert chosen(bills) == {"Loft insulation"}
    assert total_row(bills).startswith("Total £1,000 200 kg £100 ")
    assert chosen(co2) == {"Loft insulation", "Heat pump"}
    assert total_row(co2).startswith("Total £7,000 1,568 kg -£152 ")


def write_home_where_bills_only_rise(folder):
    """Write a home where the only measure within £8,000 raises bills.

    Electricity is £0.40 and the heat pump efficiency is 2.5.
    Heat pump £6,000: 10,000 x 0.8 / 2.5 = 3,200 kWh of electricity.
      CO2 2,000 - 480 = 1,520 kg, bills £1,000 - £1,280 = -£280.
    Solar would cut bills, but costs £9,000.
    """
    write_home(folder, [heat_pump(6000), solar(9000, 4)],
               electricity_price=0.40, heat_pump_efficiency=2.5)


def test_bills_goal_when_nothing_cuts_bills(tmp_path, capsys):
    write_home_where_bills_only_rise(tmp_path)
    report = run(tmp_path, capsys, 8000, "--goal", "bills")

    assert "No measure within £8,000 cuts your bills." in one_line(report)
    assert chosen(report) == set()
    assert not re.search(r"^(Measure|Total)", report, re.MULTILINE)


def test_co2_goal_when_nothing_cuts_bills(tmp_path, capsys):
    """The CO2 plan is still shown: the heat pump, 1,520 kg and -£280."""
    write_home_where_bills_only_rise(tmp_path)
    report = run(tmp_path, capsys, 8000, "--goal", "co2")

    assert chosen(report) == {"Heat pump"}
    assert total_row(report).startswith("Total £6,000 1,520 kg -£280 ")
    assert (
        "£2,000 of your budget is left. No measure within £8,000 cuts your bills."
    ) in one_line(report)


def test_leaving_bills_the_same_is_not_a_cut(tmp_path, capsys):
    """A heat pump that changes bills by exactly £0 does not cut them.

    Gas is £0.125, electricity £0.50, boiler efficiency 0.75, heat pump efficiency 3.
    Electricity: 10,000 x 0.75 / 3 = 2,500 kWh, which costs £1,250.
    Gas no longer bought: 10,000 x £0.125 = £1,250.
    """
    write_home(tmp_path, [heat_pump(6000)], gas_price=0.125, electricity_price=0.50,
               boiler_efficiency=0.75, heat_pump_efficiency=3)
    report = run(tmp_path, capsys, 8000, "--goal", "bills")

    assert "No measure within £8,000 cuts your bills." in one_line(report)
    assert chosen(report) == set()


def test_cautious_keeps_the_plan_chosen_with_normal_numbers(tmp_path, capsys):
    """Solar is chosen with normal numbers, then shown with lower savings.

    Only one measure fits in £1,500.
    Loft £1,000, 15%: £150 and 300 kg, normal and cautious.
    Solar £1,200, 1.2 kW:
      normal    1.2 x 8,760 x 0.10 = 1,051.2 kWh    £210.24   147.168 kg
      cautious  1.2 x 8,760 x 0.06 = 630.72 kWh     £126.144  88.3008 kg
    Choosing with the cautious numbers would wrongly pick loft, £150 against £126.
    """
    write_home(tmp_path, [insulation("Loft insulation", 1000, 15), solar(1200, 1.2)],
               solar_load_factor={"value": 0.10, "cautious": 0.06})
    normal = run(tmp_path, capsys, 1500, "--goal", "bills")
    cautious = run(tmp_path, capsys, 1500, "--goal", "bills", "--cautious")
    cautious_co2 = run(tmp_path, capsys, 1500, "--goal", "co2", "--cautious")

    title = "Best plan for £1,500, to cut your bills the most, checked with lower savings"
    assert title in one_line(cautious)
    assert chosen(normal) == chosen(cautious) == {"Solar panels"}
    assert " 88 kg £126" in total_row(cautious, "Total, lower savings")
    assert " 147 kg £210" in total_row(cautious, "Total, normal")

    # The other goal's plan is not mentioned with --cautious.
    assert chosen(cautious_co2) == {"Loft insulation"}
    for report in [cautious, cautious_co2]:
        assert "The plan that cuts" not in one_line(report)
        assert "This plan also cuts" not in one_line(report)
        assert "add --goal" not in one_line(report)


def test_cautious_says_if_another_plan_cuts_bills_more(tmp_path, capsys):
    """The same home as above. With lower savings, loft would cut bills more than solar.

    £150 - £126.144 = £23.856, so £24 more a year.
    """
    write_home(tmp_path, [insulation("Loft insulation", 1000, 15), solar(1200, 1.2)],
               solar_load_factor={"value": 0.10, "cautious": 0.06})
    report = run(tmp_path, capsys, 1500, "--goal", "bills", "--cautious", "--explain")

    assert (
        "another plan would cut bills by £24 more a year: Loft insulation. "
        "It would cost £1,000 and save 300 kg of CO2 a year."
    ) in one_line(report)


def test_sort_does_not_change_the_plan(tmp_path, capsys):
    """--goal picks the measures. --sort only changes the order of the rows."""
    write_two_plan_home(tmp_path)
    for sort in ["payback", "bills", "co2"]:
        bills = run(tmp_path, capsys, 6500, "--goal", "bills", "--sort", sort)
        co2 = run(tmp_path, capsys, 6500, "--goal", "co2", "--sort", sort)
        assert chosen(bills) == {"Loft insulation", "Solar panels"}
        assert chosen(co2) == {"Heat pump"}


def test_unknown_goal_is_refused(tmp_path, capsys):
    write_two_plan_home(tmp_path)
    with pytest.raises(SystemExit) as error:
        main(["--budget", "6500", "--config", str(tmp_path), "--goal", "comfort"])
    assert error.value.code != 0
