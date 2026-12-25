# Notes

## Decisions

| Decision | Reason | What would change it |
| --- | --- | --- |
| Check every combination | Exact, and 6 measures is only 64 combinations | Dozens of measures |
| Include a greedy version | Shows where a sensible shortcut fails | Nothing, it is there to compare |
| Maximise CO2 per year | Lifetime figures are less certain, so they are shown but not optimised | Better lifetime data |
| Report bad rows, don't stop | One typo shouldn't hide the other measures, but it must be visible | Data that has to be complete |
| Allow negative bill savings | A heat pump can cost more to run than gas | Nothing |

## Findings

**Greedy can lose.** With the README measures and £2,500, greedy takes A and B (650 kg) and has £500 left. A and C saves 700 kg.

**Uncertain data doesn't always matter.** At £2,000, £5,000, £8,000, £15,000 and £20,000, `measures.csv` and `measures_low.csv` give the same plan. At £12,000 they don't: the main figures choose insulation, draught-proofing and solar, and the low figures choose the heat pump alone.

**Adding savings can give an impossible answer.** At £15,000 the tool picks loft, cavity walls and a heat pump, saving 2,288 kg a year. Burning all 10,000 kWh of gas only emits 1,823 kg.

Allowing for the overlap by hand:

- Loft and cavity walls save 4,893 kWh of gas, leaving 5,107 kWh. That is 892 kg.
- The heat pump replaces only that 5,107 kWh, which saves about 713 kg, not 1,396 kg.
- The total is about 1,605 kg.

All the insulation, draught-proofing and solar would save about 1,665 kg for less money. So the simplification changes the answer, not only the size of the saving. The next version should model this overlap.
