# Notes

## Decisions

| Decision | Reason | What would change it |
| --- | --- | --- |
| Check every combination | Exact, and 6 measures is only 64 combinations | Dozens of measures |
| Include a greedy version | Shows where a sensible shortcut fails | Nothing, it is there to compare |
| Maximise CO2 per year | Lifetime figures are less certain, so they are shown but not optimised | Better lifetime data |
| Report bad rows, don't stop | One typo shouldn't hide the other measures, but it must be visible | Data that has to be complete |
| Scale the heat pump by the gas left | Simple, and it can be checked by hand | A model of the whole home, such as HEM |
| Allow one heating measure | Two can't both replace the same gas | Data with a choice of heating systems |
| Allow negative bill savings | A heat pump can cost more to run than gas | Nothing |

## Findings

**Greedy can lose.** With the README measures and £2,500, greedy takes A and B (650 kg) and has £500 left. A and C saves 700 kg.

**Adding savings gave an impossible answer.** At £15,000 the first version picked loft, cavity walls and a heat pump, saving 2,288 kg a year. Burning all 10,000 kWh of gas only emits 1,823 kg.

The planner now allows for the overlap. By hand:

- Loft and cavity walls save 435 + 457 = 892 kg. That is 49% of 1,823 kg, so 51% of the gas is left.
- The heat pump replaces only that 51%, so it saves 1,396 × 0.51 = about 713 kg.
- The total is about 1,605 kg.

All the insulation, draught-proofing and solar saves 1,665 kg for £13,100, so the best plan changed.

**Uncertain data matters at some budgets.** At £2,000, £5,000, £8,000 and £20,000, `measures.csv` and `measures_low.csv` give the same plan. At £12,000 and £15,000 they don't: the main figures choose solar and the low figures choose the heat pump. So at those budgets the choice between them is not settled by this data.

**Greedy also loses on the real data.** At £20,000 it saves 1,664 kg, against 1,947 kg for the best plan. It buys the insulation first, which leaves too little money for solar and less for the heat pump to save.
