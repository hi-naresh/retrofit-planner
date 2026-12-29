from pathlib import Path

import pytest

from retrofit.__main__ import main

HEADER = "name,cost,co2_saved,bill_saved,lifetime,type\n"


def run(*args):
    """Use the round numbers in tests/config, so editing config/ can't break a test."""
    return main([*args, "--config", str(Path(__file__).parent / "config")])


def cells(output, name):
    """The printed row for a measure, without the spacing."""
    row = next(line for line in output.splitlines() if line.startswith(name))
    return " ".join(row.removeprefix(name).split())


def test_prints_the_plan(capsys):
    """Loft: £500 ÷ £160 = 3.1 years, and £160 × 40 years ÷ £500 = 1,280%.

    £500 ÷ (0.4 t × 40 years) = £31 a tonne.
    """
    assert run("--budget", "600", "--explain") == 0
    output = capsys.readouterr().out
    assert cells(output, "Loft") == "£500 400 kg £160 40 years 3.1 years 1,280% £31"
    assert cells(output, "Total") == "£500 400 kg £160 3.1 years 1,280%"
    assert "£100 of your budget is left." in output
    assert "Overlap" not in output


def test_says_when_nothing_fits(capsys):
    run("--budget", "0")
    assert capsys.readouterr().out == "No measure fits a budget of £0.\n"


def test_what_if_changes_the_plan(capsys):
    run("--budget", "4000", "--change-cost", "Heat pump", "-62.5")
    assert "Heat pump" in capsys.readouterr().out


def test_rows_and_overlap_add_up_to_the_total(capsys):
    """The loft saves 20% of the gas, so the heat pump loses 20% of 1,800 kg and £300.

    400 + 1,800 - 360 = 1,840 kg, and 160 + 300 - 60 = £400.
    Bills: £400 × 15 years, then £160 × 25 years = £10,000, which is 95% of £10,500.
    Heat pump: £10,000 ÷ (1.8 t × 15 years) = £370 a tonne, or £463 at 80% of 1.8 t.
    """
    run("--budget", "10500", "--explain")
    output = capsys.readouterr().out
    assert cells(output, "Loft").startswith("£500 400 kg £160")
    assert cells(output, "Heat pump").startswith("£10,000 1,800 kg £300")
    assert cells(output, "Overlap") == "-360 kg -£60"
    assert cells(output, "Total") == "£10,500 1,840 kg £400 - 95%"
    assert "costs about £463 per tonne, not £370." in output


def test_the_short_report_leaves_out_the_details(capsys):
    run("--budget", "10500")
    output = capsys.readouterr().out
    assert cells(output, "Heat pump") == "£10,000 1,800 kg £300 15 years - 45%"
    assert cells(output, "Total") == "£10,500 1,840 kg £400 - 95%"
    assert "Overlap: insulation leaves less gas" in output
    assert "A dash means it wears out before it pays for itself." in output
    assert "For more, add --explain" in output
    for detail in ("tonne", "CO2 per £"):
        assert detail not in output


def test_shows_how_much_of_the_cost_is_earned_back(capsys):
    """Heat pump: £300 × 15 years = £4,500, which is 45% of £10,000. So it never pays back."""
    run("--budget", "10000", "--explain")
    output = capsys.readouterr().out
    assert "15 years - 45% £370" in cells(output, "Heat pump")
    assert "A dash means" in output


@pytest.mark.parametrize("budget", ["-1", "nan", "lots"])
def test_rejects_a_bad_budget(budget):
    with pytest.raises(SystemExit):
        run(f"--budget={budget}")


@pytest.mark.parametrize("option", ["--data", "--config"])
def test_missing_file_is_a_clear_error(capsys, option):
    assert main(["--budget", "2000", option, "nope"]) == 1
    assert "nope" in capsys.readouterr().err


def test_reports_skipped_rows(tmp_path, capsys):
    path = tmp_path / "bad.csv"
    path.write_text(HEADER + "Loft,x,1,1,1,other\n")
    run("--budget", "2000", "--data", str(path))
    assert "Skipped line 2: cost is not a number: 'x'" in capsys.readouterr().out


def test_refuses_to_save_more_gas_than_the_home_burns(tmp_path, capsys):
    path = tmp_path / "too-good.csv"
    path.write_text(HEADER + "Loft,1,1200,1,1,insulation\nWalls,1,1200,1,1,insulation\n")
    assert run("--budget", "2000", "--data", str(path)) == 1
    assert "insulation saves 2,400 kg a year" in capsys.readouterr().err
