# Notes

## Decisions

| Decision | Reason | What would change it |
| --- | --- | --- |
| Check every combination | Exact, and 6 measures is only 64 combinations | Dozens of measures |
| Include a greedy version | Shows where a sensible shortcut fails | Nothing, it is there to compare |
| Maximise CO2 per year | Lifetime figures are less certain, so they are shown but not optimised | Better lifetime data |
| Stop if a number can't be right | One wrong number can change the whole plan | A long list of measures, where one bad row shouldn't hide the rest |
| Scale the heat pump by the gas left | Simple, and it can be checked by hand | A model of the whole home, such as HEM |
| Allow one heating measure | Two can't both replace the same gas | Data with a choice of heating systems |
| Keep assumptions in `config/` and rules in the code | An assumption can be changed in one place, and every saving that depends on it follows | Nothing |
| Keep a cautious value beside the normal one | One place for each number, and `--cautious` shows whether the plan is still worth doing | A published range for every measure |
| Keep the same plan with `--cautious` | It checks the plan we recommend. Picking a new one compared two sets of numbers at once, and at £12,000 it chose a plan that raises bills | Better evidence that the lower savings are the likely ones |
| Take the heat pump grant off by default | It changes the best plan at many budgets, and `--no-grant` gives the plan without it | The grant ends or its amount changes |
| Give insulation as a percentage of the gas | It still works when the home's gas use changes | A model of the whole home, such as HEM |
| Plan for one home | The question is how to choose measures. The home is only input | A need to compare many homes |
| Test with round numbers, not the real config | Changing an assumption shouldn't break a test | Nothing |
| Allow negative bill savings | A heat pump can cost more to run than gas | Nothing |

## Findings

The findings on the real data were made without the grant. Add `--no-grant` to see them.

**Greedy can lose.** Take three invented measures, also used in the tests:

| Measure | Cost | CO2 saved a year | CO2 saved per £ |
| --- | ---: | ---: | ---: |
| A | £500 | 200 kg | 0.40 kg |
| B | £1,500 | 450 kg | 0.30 kg |
| C | £2,000 | 500 kg | 0.25 kg |

With £2,500, greedy takes A and B (650 kg) and has £500 left. A and C saves 700 kg.

**Adding savings gave an impossible answer.** At £15,000 the first version picked loft, cavity walls and a heat pump, saving 2,288 kg a year. Burning all 10,000 kWh of gas only emits 1,823 kg.

The planner now allows for the overlap. By hand:

- Loft and cavity walls save 435 + 457 = 892 kg. That is 49% of 1,823 kg, so 51% of the gas is left.
- The heat pump replaces only that 51%, so it saves 1,396 × 0.51 = about 713 kg.
- The total is about 1,605 kg.

All the insulation, draught-proofing and solar saves 1,665 kg for £13,100, so the best plan changed.

**Uncertain data matters at some budgets.** At £2,000, £5,000, £8,000 and £20,000, the best plan is the same with the normal and cautious numbers. From about £8,600 to £10,500, and from £12,000 to £19,550, it isn't. At £12,000 and £15,000 the normal numbers choose solar and the cautious ones choose the heat pump. So at those budgets the choice between them is not settled by this data.

**With cautious numbers the heat pump costs more to run.** At 2.4 units of heat for each unit of electricity, it adds £113 a year to bills instead of saving £17.

**With the grant, the cautious numbers don't change the plan.** That holds at every £50 from £250 to £30,000.

**Greedy also loses on the real data.** At £20,000 it saves 1,664 kg, against 1,947 kg for the best plan. It buys the insulation first, which leaves too little money for solar and less for the heat pump to save.

**Moving the inputs lost the checks that protected them.** The first draft of `config/` accepted two heat pumps, and claimed 2,792 kg from a home that emits 1,823 kg. The CSV loader used at the time already refused that, but the new code didn't use its check. The check moved into the config code, and the planner also stops if insulation or heating would save more gas than the home burns.
