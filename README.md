# Retrofit budget planner: the plan explained

The planner is a small Python tool that answers one question:

> “I have a fixed budget to make my home greener. Which combination of improvements cuts the most CO2?”

Retrofit means improving an existing home, for example with loft insulation or a heat pump. Each improvement is called a measure.

1. **Input:** A CSV file of 5–8 measures for one house, and a budget the user types in.
2. **Work:** The tool compares combinations of measures and finds the best one that fits the budget.
3. **Output:** The chosen measures, with the cost, CO2 and bill savings of each and in total, and how much of its cost each earns back.

## Example

With three measures and a £2,000 budget, the best choice is A and B together, saving 650 kg of CO2 a year. All numbers here are invented to keep the arithmetic easy.

| Measure | Cost | CO2 saved a year | CO2 saved per £ |
|---|---:|---:|---:|
| A | £500 | 200 kg | 0.40 kg |
| B | £1,500 | 450 kg | 0.30 kg |
| C | £2,000 | 500 kg | 0.25 kg |

Each measure is either in or out, so there are 2 × 2 × 2 = 8 combinations:

| Combination | Total cost | Within £2,000? | CO2 saved a year |
|---|---:|:---:|---:|
| Nothing | £0 | Yes | 0 kg |
| A | £500 | Yes | 200 kg |
| B | £1,500 | Yes | 450 kg |
| C | £2,000 | Yes | 500 kg |
| A + B | £2,000 | Yes | 650 kg |
| A + C | £2,500 | No | 700 kg |
| B + C | £3,500 | No | 950 kg |
| A + B + C | £4,000 | No | 1,150 kg |


## Run it

Needs Python 3.10 or later, with nothing else to install.

```
python -m retrofit --budget 8000
python -m retrofit --budget 8000 --explain
python -m retrofit --budget 8000 --data data/measures_low.csv
python -m retrofit --budget 8000 --change-cost "Air source heat pump" 20
```

`--explain` adds how long each measure lasts, how soon it pays back, the cost per tonne of CO2, fuller notes and a comparison with buying the most CO2 per £ first.

## Change an assumption

The numbers the planner starts from are in two files, most with a source beside them:

| File | What it holds |
| --- | --- |
| `config/assumptions.json` | True for any home: prices, emissions, efficiencies |
| `config/home.json` | This home: gas used, and each measure's cost (£), lifetime (years) and size |

Change a number, save, and run the planner again. It works out the savings from these files every time. To compare two versions, copy the folder and point to it:

```
python -m retrofit --budget 8000 --config my-copy
```

The planner stops with a message if a number can't be right, such as an efficiency of 83 instead of 0.83. With `--data`, measures come from the CSV file with their savings already worked out, so only the home's gas comes from `config/`.

## Tests

To run the tests: `pip install pytest`, then `python -m pytest`.

## Limits

- **Only the biggest overlap is modelled.** Insulation leaves less gas for a heat pump to replace, so the planner takes that off. Insulation measures are still added to each other.
- **What solar saves on bills is a fixed value for each kWh made.** It doesn't follow the electricity price, because it depends on how much power the home uses itself.
- The figures describe a typical home, and some are estimates. See [data/SOURCES.md](data/SOURCES.md).
- Decisions and findings are in [NOTES.md](NOTES.md).
