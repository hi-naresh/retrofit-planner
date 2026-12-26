import pytest

from retrofit.loader import load_measures

HEADER = "name,cost,co2_saved,bill_saved,lifetime,type\n"


@pytest.fixture
def write_csv(tmp_path):
    def write(text):
        path = tmp_path / "measures.csv"
        path.write_text(text, encoding="utf-8")
        return path

    return write


def test_reads_a_valid_row(write_csv):
    result = load_measures(write_csv(HEADER + "Loft,500,200,100,40,other\n"))
    loft = result.measures[0]
    assert (loft.name, loft.cost, loft.co2_saved) == ("Loft", 500, 200)
    assert (loft.bill_saved, loft.lifetime) == (100, 40)
    assert result.skipped == []


@pytest.mark.parametrize(
    "row, reason",
    [
        ("Loft,,200,100,40,other", "cost is not a number: ''"),
        ("Loft,cheap,200,100,40,other", "cost is not a number: 'cheap'"),
        ("Loft,nan,200,100,40,other", "cost is not a number: 'nan'"),
        ("Loft,-5,200,100,40,other", "cost is negative"),
        ("Loft,500,-1,100,40,other", "co2_saved is negative"),
        ("Loft,500,200,100,0,other", "lifetime must be above 0"),
        ("Loft,500,200", "bill_saved is not a number: ''"),
        ("Loft,500,200,100,40,magic", "type is not one of insulation, heating, other: 'magic'"),
        (",500,200,100,40,other", "name is empty"),
    ],
)
def test_reports_a_bad_row_with_its_line_and_reason(write_csv, row, reason):
    result = load_measures(write_csv(HEADER + row + "\n"))
    assert result.measures == []
    assert result.skipped == [(2, reason)]


def test_a_bad_row_does_not_stop_the_good_ones(write_csv):
    result = load_measures(write_csv(HEADER + "Bad,x,1,1,1,other\nGood,500,200,100,40,other\n"))
    assert [m.name for m in result.measures] == ["Good"]


def test_skips_a_repeated_name(write_csv):
    result = load_measures(write_csv(HEADER + "Loft,500,200,100,40,other\nLoft,1,1,1,1,other\n"))
    assert len(result.measures) == 1
    assert result.skipped == [(3, "duplicate name: Loft")]


def test_allows_bills_to_go_up(write_csv):
    result = load_measures(write_csv(HEADER + "Heat pump,500,200,-20,15,other\n"))
    assert result.measures[0].bill_saved == -20


def test_missing_column_is_an_error(write_csv):
    with pytest.raises(ValueError, match="missing columns: lifetime, type"):
        load_measures(write_csv("name,cost,co2_saved,bill_saved\n"))


def test_skips_a_second_heating_measure(write_csv):
    rows = "Heat pump,500,200,1,15,heating\nNew boiler,400,100,1,15,heating\n"
    result = load_measures(write_csv(HEADER + rows))
    assert [m.name for m in result.measures] == ["Heat pump"]
    assert result.skipped == [(3, "only one heating measure is supported")]
