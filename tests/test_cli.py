from pathlib import Path

import pytest

from retrofit.__main__ import main

HEADER = "name,cost,co2_saved,bill_saved,lifetime,type\n"


def run(*args):
    """Use the round numbers in tests/config, so editing config/ can't break a test."""
    return main([*args, "--config", str(Path(__file__).parent / "config")])


def test_prints_the_plan(capsys):
    assert run("--budget", "600") == 0
    output = capsys.readouterr().out
    assert "Loft" in output
    assert "Total cost:       £500 (£100 left)" in output
    assert "CO2 saved:        400 kg a year" in output


def test_says_when_nothing_fits(capsys):
    run("--budget", "0")
    assert "No measure fits a budget of £0." in capsys.readouterr().out


def test_what_if_changes_the_plan(capsys):
    run("--budget", "4000", "--change-cost", "Heat pump", "-62.5")
    assert "Heat pump" in capsys.readouterr().out


def test_shows_the_overlap_only_when_there_is_some(capsys):
    """The loft saves 20% of the gas, so the heat pump keeps 80% of 1,800 kg."""
    run("--budget", "10500")
    assert "1,840 kg a year (after taking off 360 kg of overlap)" in capsys.readouterr().out
    run("--budget", "600")
    assert "overlap" not in capsys.readouterr().out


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
