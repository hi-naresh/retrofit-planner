# Retrofit budget planner

A command-line tool that picks the home energy improvements that cut the most CO2 for a given budget. It handles insulation, draught-proofing, a heat pump and solar panels, and reports the cost, bill savings and payback of each.

The included data describes a typical gas-heated, three-bedroom semi in Great Britain. To plan for another home, edit the config files.

## Installation

Requires Python 3.10 or later. There are no other dependencies.

```
git clone https://github.com/hi-naresh/retrofit-planner.git
cd retrofit-planner
```

## Usage

```
$ python -m retrofit --budget 8000
Best plan for £8,000

                                 CO2 reduced  Bills cut                  Pays    Bills saved
Measure                    Cost     per year   per year     Lasts     back in  over its life
--------------------------------------------------------------------------------------------
Loft insulation            £750       435 kg       £190  42 years   3.9 years         £7,980
Draught-proofing           £250       126 kg        £55  10 years   4.5 years           £550
Cavity wall insulation   £2,200       457 kg       £200  42 years  11.0 years         £8,400
Floor insulation         £2,300       126 kg        £55  42 years  41.8 years         £2,310
--------------------------------------------------------------------------------------------
Total                    £5,500     1,144 kg       £500            11.1 years        £19,240

£2,500 of your budget is left.
Bills saved over its life: energy bills you avoid until it wears out, at today's
prices, before taking off the cost. It is money you don't spend, not money paid to you.

For more, add --explain
```

| Option | Description |
| --- | --- |
| `--budget BUDGET` | Budget in pounds. Required. |
| `--explain` | Add cost per tonne of CO2, bills saved as a share of cost, and fuller notes. |
| `--cautious` | Show what the same plan saves if the measures perform worse than expected. |
| `--change-cost NAME PERCENT` | Change the cost of one measure by a percentage. |
| `--sort {payback,bills,co2}` | Order the measures by fastest payback (default), bills cut or CO2 reduced. The plan stays the same. |
| `--timeline` | Show how much of the cost has come back after 2, 5 and 10 years. |
| `--config FOLDER` | Read the config files from another folder. |

For example, to see the plan if heat pumps were 20% cheaper:

```
python -m retrofit --budget 20000 --change-cost "Air source heat pump" -20
```

## Configuration

| File | Contents |
| --- | --- |
| `config/home.json` | The home's gas use, and the cost, lifetime and size of each measure |
| `config/assumptions.json` | Energy prices, emissions factors and efficiencies |

Each value is stored with a link to its source. Some also have a lower value, used by `--cautious`:

```json
"heat_pump_efficiency": {
  "value": 2.8,
  "cautious": 2.4,
  "source": "https://..."
}
```

Savings are calculated from these files on every run. Values outside a plausible range, such as a boiler efficiency of 83 instead of 0.83, are rejected with an error.

To plan for another home, copy `config/`, edit the copy and pass it with `--config`.

## How it works

The planner checks every combination of measures that fits the budget and keeps the one that saves the most CO2 a year. If two save the same, it keeps the cheaper one. Six measures give 64 combinations, so this is instant, but the number doubles with each measure added.

Insulation and heat pumps both save gas, so their savings can't simply be added together. The planner reduces the heat pump's saving by the share of gas that insulation has already cut, and shows the difference as an "Overlap" row.

[NOTES.md](NOTES.md) records the design decisions. [SOURCES.md](SOURCES.md) lists the calculations by hand and the weak points in the data.

## Limitations

- Overlap is modelled between insulation and a heat pump, but not between two insulation measures, whose savings are added together. Plans with several may overstate the saving.
- The £12,000 heat pump cost is treated as the price before any grant, and no grant is taken off. The source doesn't say whether it already includes one.
- Energy prices are Ofgem's price cap for October to December 2026, and are assumed to stay the same for the life of each measure.
- Solar bill savings use a fixed value per kWh generated. Changing the electricity price in the config does not change them.
- Only one heating measure can be listed.

The results are estimates for comparing options, not a survey of a particular home.

## Development

```
pip install pytest
python -m pytest
```

| Module | Purpose |
| --- | --- |
| `cli.py` | Command-line options |
| `config.py` | Loads and checks the config files |
| `savings.py` | CO2 and bill savings for each type of measure |
| `models.py` | `Measure` and `Plan`, including the overlap calculation |
| `planner.py` | Finds the best plan |
| `metrics.py` | Payback, lifetime savings and cost per tonne |
| `report.py` | Formats the output |

## Licence

[MIT](LICENSE)
