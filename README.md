# Retrofit budget planner: the plan explained

The planner is a small Python tool that answers one question:

> “I have a fixed budget to make my home greener. Which combination of improvements cuts the most CO2?”

Retrofit means improving an existing home, for example with loft insulation or a heat pump. Each improvement is called a measure.

1. **Input:** A CSV file of 5–8 measures for one house, and a budget the user types in.
2. **Work:** The tool compares combinations of measures and finds the best one that fits the budget.
3. **Output:** The chosen measures, total cost, CO2 saved, and how long they take to pay for themselves.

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
python -m retrofit --budget 8000 --data data/measures_low.csv
python -m retrofit --budget 8000 --change-cost "Air source heat pump" 20
```

To run the tests: `pip install pytest`, then `python -m pytest`.

## Limits

- **Only the biggest overlap is modelled.** Insulation leaves less gas for a heat pump to replace, so the planner takes that off. Insulation measures are still added to each other.
- The figures describe a typical home, and some are estimates. See [data/SOURCES.md](data/SOURCES.md).
- Decisions and findings are in [NOTES.md](NOTES.md).
