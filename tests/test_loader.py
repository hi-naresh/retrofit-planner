import pytest

from retrofit.loader import load_measures

HEADER = "name,cost,co2_saved,bill_saved,lifetime\n"


@pytest.fixture
def write_csv(tmp_path):
    def write(text):
        path = tmp_path / "measures.csv"
        path.write_text(text, encoding="utf-8")
        return path

    return write


def test_reads_a_valid_row(write_csv):
    result = load_measures(write_csv(HEADER + "Loft,500,200,100,40\n"))
    loft = result.measures[0]
    assert (loft.name, loft.cost, loft.co2_saved) == ("Loft", 500, 200)
    assert (loft.bill_saved, loft.lifetime) == (100, 40)
    assert result.skipped == []


@pytest.mark.parametrize(
    "row, reason",
    [
        ("Loft,,200,100,40", "cost is not a number: ''"),
        ("Loft,cheap,200,100,40", "cost is not a number: 'cheap'"),
        ("Loft,nan,200,100,40", "cost is not a number: 'nan'"),
        ("Loft,-5,200,100,40", "cost is negative"),
        ("Loft,500,-1,100,40", "co2_saved is negative"),
        ("Loft,500,200,100,0", "lifetime must be above 0"),
        ("Loft,500,200", "bill_saved is not a number: ''"),
        (",500,200,100,40", "name is empty"),
    ],
)
def test_reports_a_bad_row_with_its_line_and_reason(write_csv, row, reason):
    result = load_measures(write_csv(HEADER + row + "\n"))
    assert result.measures == []
    assert result.skipped == [(2, reason)]


def test_a_bad_row_does_not_stop_the_good_ones(write_csv):
    result = load_measures(write_csv(HEADER + "Bad,x,1,1,1\nGood,500,200,100,40\n"))
    assert [m.name for m in result.measures] == ["Good"]


def test_skips_a_repeated_name(write_csv):
    result = load_measures(write_csv(HEADER + "Loft,500,200,100,40\nLoft,1,1,1,1\n"))
    assert len(result.measures) == 1
    assert result.skipped == [(3, "duplicate name: Loft")]


def test_allows_bills_to_go_up(write_csv):
    result = load_measures(write_csv(HEADER + "Heat pump,500,200,-20,15\n"))
    assert result.measures[0].bill_saved == -20


def test_missing_column_is_an_error(write_csv):
    with pytest.raises(ValueError, match="missing columns: lifetime"):
        load_measures(write_csv("name,cost,co2_saved,bill_saved\n"))
