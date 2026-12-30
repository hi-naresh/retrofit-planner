# Retrofit budget planner: the plan explained

The planner is a small Python tool that answers one question:

> “I have a fixed budget to make my home greener. Which combination of improvements cuts the most CO2?”

Retrofit means improving an existing home, for example with loft insulation or a heat pump. Each improvement is called a measure.

1. **Input:** Two config files describing one home and its possible measures, and a budget the user types in.
2. **Work:** The tool compares combinations of measures and finds the best one that fits the budget.
3. **Output:** The chosen measures, with the cost, CO2 and bill savings of each and in total, and the bills each saves over its life, in pounds.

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
python -m retrofit --budget 8000 --cautious
python -m retrofit --budget 8000 --change-cost "Air source heat pump" 20
python -m retrofit --budget 8000 --sort co2
```

`--cautious` keeps the same plan and shows what it would save if our numbers are too hopeful. It is a what-if, not a forecast. With `--explain`, it also says if another plan would then save more CO2.

`--explain` adds the bills saved as a share of cost, the cost per tonne of CO2, fuller notes and a comparison with buying the most CO2 per £ first.

`--sort` changes the order of the measures, never the plan: `payback` (fastest first, the default), `bills` or `co2` (biggest saving first).

## Change an assumption

The numbers the planner starts from are in two files:

| File | What it holds |
| --- | --- |
| `config/assumptions.json` | True for any home: prices, emissions, efficiencies |
| `config/home.json` | This home: gas used, and each measure's cost (£), lifetime (years) and size |

Each number has a link to its source. A note says where to look on the page, or that we worked the number out or chose it. The uncertain ones also have a cautious value:

```
"solar_load_factor": {
  "value": 0.101,
  "cautious": 0.09,
  "source": "https://...",
  "note": "Median for 2025/26: 10.1%",
  "cautious_source": "https://...",
  "cautious_note": "The weighted mean in the same report: 9.0%"
}
```

Change a number, save, and run the planner again. It works out the savings from these files every time. To compare two versions, copy the folder and point to it:

```
python -m retrofit --budget 8000 --config my-copy
```

The planner stops with a message if a number can't be right, such as an efficiency of 83 instead of 0.83.

## Tests

To run the tests: `pip install pytest`, then `python -m pytest`.

## Limits

- **Only the biggest overlap is modelled.** Insulation leaves less gas for a heat pump to replace, so the planner takes that off. Insulation measures are still added to each other.
- **What solar saves on bills is a fixed value for each kWh made.** It doesn't follow the electricity price, because it depends on how much power the home uses itself.
- The figures describe a typical home, and some are estimates. See [SOURCES.md](SOURCES.md).
- Decisions and findings are in [NOTES.md](NOTES.md).
