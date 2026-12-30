"""Uses tests/config, where the numbers are round and every answer can be checked by hand.

The real config/ is free to change, so these tests only check that it loads.
"""

import json
import shutil
from pathlib import Path

import pytest

from retrofit.config import CONFIG, load_config

ROUND_NUMBERS = Path(__file__).parent / "config"


@pytest.fixture
def config(tmp_path):
    """A copy of tests/config that a test can change."""
    return shutil.copytree(ROUND_NUMBERS, tmp_path / "config")


def change(path, edit):
    content = json.loads(path.read_text(encoding="utf-8"))
    edit(content)
    path.write_text(json.dumps(content), encoding="utf-8")


def savings(folder, cautious=False):
    measures, _ = load_config(folder, cautious)
    return {m.name: (m.co2_saved, m.bill_saved) for m in measures}


@pytest.mark.parametrize("cautious", [False, True])
def test_the_real_config_loads(cautious):
    load_config(cautious=cautious)


def test_every_real_number_has_a_link_to_its_source():
    shared = json.loads((CONFIG / "assumptions.json").read_text(encoding="utf-8"))
    home = json.loads((CONFIG / "home.json").read_text(encoding="utf-8"))
    entries = [*shared.values(), home["gas_kwh"]]
    for measure in home["measures"]:
        entries += [entry for key, entry in measure.items() if key not in ("name", "type")]
    for entry in entries:
        assert entry["source"].startswith("https://"), entry
        if "cautious" in entry:
            assert entry["cautious_source"].startswith("https://"), entry
            assert entry["cautious_note"], entry


def test_savings_match_the_sums_done_by_hand():
    """Loft: 20% of 10,000 = 2,000 kWh. 2,000 × 0.2 = 400 kg and × £0.08 = £160.

    Heat pump: 10,000 × 0.8 ÷ 4 = 2,000 kWh of electricity.
    10,000 × 0.2 − 2,000 × 0.1 = 1,800 kg. 10,000 × £0.08 − 2,000 × £0.25 = £300.

    Solar: 5 × 8,760 × 0.1 = 4,380 kWh. 4,380 × 0.09 = 394 kg and × £0.05 = £219.
    """
    assert savings(ROUND_NUMBERS) == {
        "Loft": (400, 160), "Heat pump": (1800, 300), "Solar": (394, 219),
    }
    assert load_config(ROUND_NUMBERS)[1] == 2000


def test_cautious_numbers_are_used_only_where_there_is_one():
    """Loft: 15% of 10,000 = 1,500 kWh. 1,500 × 0.2 = 300 kg and × £0.08 = £120.

    Heat pump: 8,000 ÷ 2 = 4,000 kWh of electricity.
    2,000 − 4,000 × 0.1 = 1,600 kg. £800 − 4,000 × £0.25 = −£200, so bills go up.
    """
    assert savings(ROUND_NUMBERS, cautious=True) == {
        "Loft": (300, 120), "Heat pump": (1600, -200), "Solar": (394, 219),
    }


def test_doubling_the_gas_doubles_what_depends_on_it(config):
    change(config / "home.json", lambda home: home["gas_kwh"].update(value=20000))
    assert savings(config) == {
        "Loft": (800, 320), "Heat pump": (3600, 600), "Solar": (394, 219),
    }


def test_a_plain_number_works_too(config):
    change(config / "home.json", lambda home: home.update(gas_kwh=20000))
    assert savings(config)["Loft"] == (800, 320)


@pytest.mark.parametrize("bad", [83, 0, -1, "0.83", None, True, float("nan")])
def test_a_bad_assumption_is_named(config, bad):
    change(config / "assumptions.json", lambda a: a["boiler_efficiency"].update(value=bad))
    with pytest.raises(ValueError, match="boiler_efficiency must be a number from 0.5 to 1"):
        load_config(config)


@pytest.mark.parametrize("bad", [0, 0.00001])
def test_gas_that_emits_almost_nothing_is_refused(config, bad):
    change(config / "assumptions.json", lambda a: a["gas_co2"].update(value=bad))
    with pytest.raises(ValueError, match="gas_co2 must be a number from 0.1 to 1"):
        load_config(config)


def test_too_little_gas_to_be_a_real_home_is_refused(config):
    """2 kWh × 0.2 is 0.4 kg, which rounds to 0. The planner divides by this number."""
    change(config / "home.json", lambda home: home["gas_kwh"].update(value=2))
    with pytest.raises(ValueError, match="gas_kwh must be a number from 100 to"):
        load_config(config)


def test_a_missing_assumption_is_named(config):
    change(config / "assumptions.json", lambda a: a.pop("gas_price"))
    with pytest.raises(ValueError, match="gas_price must be a number"):
        load_config(config)


@pytest.mark.parametrize(
    "extra, reason",
    [
        ({"name": "Loft", "type": "heating"}, "duplicate name: Loft"),
        ({"name": "Second pump", "type": "heating"}, "Second pump: only one heating measure"),
        ({"name": "Walls", "type": "insulation", "gas_saved_percent": 150}, "Walls: gas_saved"),
        ({"name": "Windows", "type": "magic"}, "Windows: type is not one of"),
        ({"type": "heating"}, "the measure has no name"),
        ({"name": "Walls", "type": "insulation", "gas_saved_percent": 90}, "saves 2,200 kg"),
        ({"name": "Walls", "type": "heating", "cost": -5}, "Walls: cost must be"),
    ],
)
def test_a_measure_that_cannot_be_used_is_named(config, extra, reason):
    row = {"cost": 100, "lifetime": 10, **extra}
    change(config / "home.json", lambda home: home["measures"].append(row))
    with pytest.raises(ValueError, match=reason):
        load_config(config)


def test_no_measures_is_a_clear_error(config):
    change(config / "home.json", lambda home: home.pop("measures"))
    with pytest.raises(ValueError, match="home.json has no measures"):
        load_config(config)


@pytest.mark.parametrize("name", ["assumptions.json", "home.json"])
@pytest.mark.parametrize("content", ["[]", '"text"', "5", "null"])
def test_a_file_that_is_not_an_object_is_a_clear_error(config, name, content):
    (config / name).write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match=f"{name} must be an object"):
        load_config(config)


@pytest.mark.parametrize("bad", [{"name": "Loft"}, "Loft", 5])
def test_measures_that_are_not_a_list_are_a_clear_error(config, bad):
    change(config / "home.json", lambda home: home.update(measures=bad))
    with pytest.raises(ValueError, match="measures in home.json must be a list"):
        load_config(config)


@pytest.mark.parametrize("bad", ["Loft", 5, None, ["Loft"]])
def test_a_measure_that_is_not_an_object_is_a_clear_error(config, bad):
    change(config / "home.json", lambda home: home["measures"].append(bad))
    with pytest.raises(ValueError, match="measure 4 in home.json must be an object"):
        load_config(config)


@pytest.mark.parametrize("bad", [5, ["Loft"], {"value": "Loft"}])
def test_a_name_that_is_not_text_is_a_clear_error(config, bad):
    change(config / "home.json", lambda home: home["measures"][0].update(name=bad))
    with pytest.raises(ValueError, match="the measure's name must be text"):
        load_config(config)


def test_broken_json_is_a_clear_error(config):
    (config / "home.json").write_text("{", encoding="utf-8")
    with pytest.raises(ValueError, match="home.json is not valid JSON"):
        load_config(config)
