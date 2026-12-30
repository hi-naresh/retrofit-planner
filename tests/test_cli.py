import json
import shutil
from pathlib import Path

import pytest

from retrofit.cli import main


def run(*args):
    """Use the round numbers in tests/config, so editing config/ can't break a test."""
    return main([*args, "--config", str(Path(__file__).parent / "config")])


def cells(output, name):
    """The printed row for a measure, without the spacing."""
    row = next(line for line in output.splitlines() if line.startswith(name))
    return " ".join(row.removeprefix(name).split())


def test_prints_the_plan(capsys):
    """Loft: £500 ÷ £160 = 3.1 years, and £160 × 40 years = £6,400, 1,280% of £500.

    £500 ÷ (0.4 t × 40 years) = £31 a tonne.
    """
    assert run("--budget", "600", "--explain") == 0
    output = capsys.readouterr().out
    assert cells(output, "Loft") == "£500 400 kg £160 40 years 3.1 years £6,400 1,280% £31"
    assert cells(output, "Total") == "£500 400 kg £160 3.1 years £6,400 1,280%"
    assert "£100 of your budget is left." in output
    assert "Overlap" not in output


def test_says_when_nothing_fits(capsys):
    run("--budget", "0")
    assert capsys.readouterr().out == "No measure fits a budget of £0.\n"


def test_what_if_changes_the_plan(capsys):
    run("--budget", "4000", "--change-cost", "Heat pump", "-62.5")
    assert "Heat pump" in capsys.readouterr().out


def test_grant_is_taken_off_unless_turned_off(capsys, tmp_path):
    """£10,000 less £4,000 is £6,000. A 10% dearer quote is £11,000, so £7,000."""
    config = shutil.copytree(Path(__file__).parent / "config", tmp_path / "config")
    home = json.loads((config / "home.json").read_text(encoding="utf-8"))
    next(m for m in home["measures"] if m["type"] == "heating")["grant"] = 4000
    (config / "home.json").write_text(json.dumps(home), encoding="utf-8")

    def heat_pump(*args):
        main(["--budget", "20000", "--config", str(config), *args])
        output = capsys.readouterr().out
        return cells(output, "Heat pump").split()[0], "Grant:" in output

    assert heat_pump() == ("£6,000", True)
    assert heat_pump("--change-cost", "Heat pump", "10") == ("£7,000", True)
    assert heat_pump("--no-grant") == ("£10,000", False)

    main(["--budget", "20000", "--config", str(config), "--explain"])
    assert "Cost per tonne is what you pay, after the grant." in capsys.readouterr().out


def test_rows_and_overlap_add_up_to_the_total(capsys):
    """The loft saves 20% of the gas, so the heat pump loses 20% of 1,800 kg and £300.

    400 + 1,800 - 360 = 1,840 kg, and 160 + 300 - 60 = £400.
    Over its life the overlap is £60 × 15 years = £900.
    Bills: £400 × 15 years, then £160 × 25 years = £10,000, which is 95% of £10,500.
    Heat pump: £10,000 ÷ (1.8 t × 15 years) = £370 a tonne, or £463 at 80% of 1.8 t.
    """
    run("--budget", "10500", "--explain")
    output = capsys.readouterr().out
    assert cells(output, "Loft").startswith("£500 400 kg £160")
    assert cells(output, "Heat pump").startswith("£10,000 1,800 kg £300")
    assert cells(output, "Overlap") == "-360 kg -£60 -£900"
    assert cells(output, "Total") == "£10,500 1,840 kg £400 - £10,000 95%"
    assert "costs about £463 per tonne, not £370." in output


def test_the_short_report_leaves_out_the_details(capsys):
    run("--budget", "10500")
    output = capsys.readouterr().out
    assert cells(output, "Heat pump") == "£10,000 1,800 kg £300 15 years - £4,500"
    assert cells(output, "Total") == "£10,500 1,840 kg £400 - £10,000"
    assert "Overlap: insulation leaves less gas" in output
    assert "A dash means it wears out before it pays for itself." in output
    assert "For more, add --explain" in output
    assert "before taking off the cost. It is money you don't spend, not money paid to you." in output
    for detail in ("tonne", "CO2 per £", "%"):
        assert detail not in output


def test_explain_shows_bills_saved_as_a_share_of_cost(capsys):
    """Heat pump: £300 × 15 years = £4,500, which is 45% of £10,000. So it never pays back."""
    run("--budget", "10000", "--explain")
    output = capsys.readouterr().out
    assert "15 years - £4,500 45% £370" in cells(output, "Heat pump")
    assert "A dash means" in output


@pytest.mark.parametrize("budget", ["-1", "nan", "lots"])
def test_rejects_a_bad_budget(budget):
    with pytest.raises(SystemExit):
        run(f"--budget={budget}")


def test_missing_folder_is_a_clear_error(capsys):
    assert main(["--budget", "2000", "--config", "nope"]) == 1
    assert "nope" in capsys.readouterr().err


def test_cautious_keeps_the_plan_and_lowers_the_savings(capsys):
    """Loft: 300 kg and £120. Heat pump: 1,600 kg and -£200, with 85% of the gas left.

    300 + 1,360 = 1,660 kg and 120 - 170 = -£50, against 1,840 kg and £400.
    """
    run("--budget", "10500", "--cautious")
    output = capsys.readouterr().out
    assert cells(output, "Loft").startswith("£500 300 kg £120")
    assert cells(output, "Heat pump").startswith("£10,000 1,600 kg -£200")
    assert cells(output, "Total, lower savings").startswith("£10,500 1,660 kg -£50")
    assert cells(output, "Total, normal").startswith("£10,500 1,840 kg £400")
    assert "it saves 180 kg less CO2 and £450 less on bills each year." in output
    assert "a minus under Bills cut adds to your bills" in output


def test_cautious_keeps_the_plan_when_another_would_save_more(capsys):
    """Loft beats solar by 400 kg to 394. On the cautious numbers it is 300 to 394."""
    run("--budget", "5000", "--cautious", "--explain")
    output = capsys.readouterr().out
    assert "\nLoft " in output
    assert "another plan would save 94 kg more CO2 a year:\nSolar." in output
    assert "It would cost £5,000 and cut bills by £219 a year." in output


def test_cautious_says_when_the_plan_is_still_the_best(capsys):
    run("--budget", "600", "--cautious", "--explain")
    assert "it is still the best plan for CO2" in capsys.readouterr().out


def test_cautious_uses_a_changed_cost(capsys):
    run("--budget", "600", "--cautious", "--change-cost", "Loft", "10")
    output = capsys.readouterr().out
    assert cells(output, "Total, lower savings").startswith("£550 300 kg")
