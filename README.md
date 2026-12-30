# Retrofit budget planner

A command-line tool that picks the home energy improvements that cut the most CO2, or cut bills the most, for a given budget. It handles insulation, draught-proofing, a heat pump and solar panels, and reports the cost, bill savings and payback of each.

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
Air source heat pump     £4,500     1,396 kg        £17  15 years           -           £255
Overlap                              -818 kg       -£79                              -£2,355
--------------------------------------------------------------------------------------------
Total                    £7,700     1,596 kg       £383            21.2 years        £14,830

£300 of your budget is left.
The plan that cuts your bills the most costs £5,500. It cuts bills by £20 more a year,
but saves 674 kg less CO2. To see it, add --goal bills
Overlap: insulation leaves less gas for the other measures to save.
Grant: the heat pump is £12,000, less £7,500 from the Boiler Upgrade Scheme.
You are likely to qualify if you own the home, it is in England or Wales, and the
heat pump replaces a boiler or electric heating. Most new builds and social housing
don't qualify, nor do homes already funded for a heat pump. Your installer confirms it.
To plan without the grant, add --no-grant
Bills saved over its life: energy bills you avoid until it wears out, at today's
prices, before taking off the cost. It is money you don't spend, not money paid to you.
A dash means it wears out before it pays for itself.

For more, add --explain
```

| Option | Description |
| --- | --- |
| `--budget BUDGET` | Budget in pounds. Required. |
| `--goal {co2,bills}` | Choose the plan that cuts the most CO2 (default) or cuts bills the most. |
| `--explain` | Add cost per tonne of CO2, bills saved as a share of cost, and fuller notes. |
| `--cautious` | Show what the same plan saves if the measures perform worse than expected. |
| `--change-cost NAME PERCENT` | Change the cost of one measure by a percentage. |
| `--no-grant` | Plan without the £7,500 heat pump grant, which is taken off by default. |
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

The planner checks every combination of measures that fits the budget and keeps the one that saves the most CO2 a year, or with `--goal bills`, the one that cuts bills the most in a year. If two save the same, it keeps the cheaper one. Six measures give 64 combinations, so this is instant, but the number doubles with each measure added.

Insulation and heat pumps all save gas, so their savings can't simply be added together. Each insulation measure saves its percentage of the gas the others leave, and a heat pump replaces only what is left after that. The difference from simply adding is shown as an "Overlap" row.

[NOTES.md](NOTES.md) records the design decisions. [SOURCES.md](SOURCES.md) lists the calculations by hand and the weak points in the data.

## Limitations

- Overlap is a simple rule: each measure saves the same percentage of whatever gas is left. In a real home it depends on the building.
- The £7,500 grant is only for some homes in England and Wales, and the planner doesn't check yours. The £12,000 heat pump cost is treated as the price before the grant, which the source doesn't say.
- Energy prices are Ofgem's price cap for October to December 2026, and are assumed to stay the same for the life of each measure.
- Solar bill savings use a fixed value per kWh generated. Changing the electricity price in the config does not change them.
- Only one heating measure can be listed.

The results are estimates for comparing options, not a survey of a particular home.

## Development

Run the tests in a virtual environment, so that other pytest plugins on your machine don't interfere:

```
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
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
