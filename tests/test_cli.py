import pytest

from retrofit.__main__ import main


def test_prints_the_plan_for_the_real_data(capsys):
    assert main(["--budget", "2000"]) == 0
    output = capsys.readouterr().out
    assert "Loft insulation" in output
    assert "Total cost:       £1,000 (£1,000 left)" in output
    assert "CO2 saved:        561 kg a year" in output


def test_says_when_nothing_fits(capsys):
    main(["--budget", "0"])
    assert "No measure fits a budget of £0." in capsys.readouterr().out


def test_what_if_changes_the_plan(capsys):
    main(["--budget", "8000", "--change-cost", "Air source heat pump", "-62.5"])
    assert "Air source heat pump" in capsys.readouterr().out


def test_shows_the_overlap_only_when_there_is_some(capsys):
    main(["--budget", "20000"])
    assert "1,947 kg a year (after taking off 96 kg of overlap)" in capsys.readouterr().out
    main(["--budget", "2000"])
    assert "overlap" not in capsys.readouterr().out


@pytest.mark.parametrize("budget", ["-1", "nan", "lots"])
def test_rejects_a_bad_budget(budget):
    with pytest.raises(SystemExit):
        main([f"--budget={budget}"])


def test_missing_file_is_a_clear_error(capsys):
    assert main(["--budget", "2000", "--data", "nope.csv"]) == 1
    assert "nope.csv" in capsys.readouterr().err


def test_reports_skipped_rows(tmp_path, capsys):
    path = tmp_path / "bad.csv"
    path.write_text("name,cost,co2_saved,bill_saved,lifetime,type\nLoft,x,1,1,1,other\n")
    main(["--budget", "2000", "--data", str(path)])
    assert "Skipped line 2: cost is not a number: 'x'" in capsys.readouterr().out
