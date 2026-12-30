# Notes

## Decisions

| Decision | Reason | What would change it |
| --- | --- | --- |
| Check every combination | Exact, and 6 measures is only 64 combinations | Dozens of measures |
| Include a greedy version | Shows where a sensible shortcut fails | Nothing, it is there to compare |
| Maximise the saving in one year | Lifetime figures are less certain, so they are shown but not optimised | Better lifetime data |
| Let the homeowner choose CO2 or bills, with CO2 as the default | The two often need different plans, and the report shows what the other goal would change | Wanting a mix of the two, such as a price on each kg of CO2 |
| Stop if a number can't be right | One wrong number can change the whole plan | A long list of measures, where one bad row shouldn't hide the rest |
| Let each insulation measure save a share of the gas left | Two that each halve the gas save 75%, not all of it | A model of the whole home, such as HEM |
| Scale the heat pump by the gas left | Simple, and it can be checked by hand | A model of the whole home, such as HEM |
| Allow one heating measure | Two can't both replace the same gas | Data with a choice of heating systems |
| Keep assumptions in `config/` and rules in the code | An assumption can be changed in one place, and every saving that depends on it follows | Nothing |
| Keep a cautious value beside the normal one | One place for each number, and `--cautious` shows whether the plan is still worth doing | A published range for every measure |
| Keep the same plan with `--cautious` | It checks the plan we recommend. Picking a new one would compare two sets of numbers at once | Better evidence that the lower savings are the likely ones |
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

- Loft insulation saves 23.84% of 10,000 kWh, so 7,616 kWh is left.
- Cavity walls save 25.09% of that, so 5,705 kWh is left. The two save 4,295 kWh, which is 783 kg.
- The heat pump replaces only that 57%, so it saves 1,396 × 0.57 = about 796 kg.
- The total is about 1,579 kg.

**Two insulation measures overlap too.** An earlier version allowed for the heat pump but still added insulation savings together. At £8,000 that gave 1,144 kg instead of 922 kg, and at £12,000 and £15,000 it picked solar where the heat pump saves more CO2.

**At £12,000 the most CO2 isn't the best deal.** The heat pump saves 1,396 kg and £17 a year. Loft, cavity walls, draught-proofing and solar save 1,376 kg and £629 a year, for £1,200 less. With CO2 as the goal, the planner picks the heat pump for the extra 20 kg. With `--goal bills` it picks the other plan.

**The cautious numbers don't change the plan.** At every £50 step from £250 to £30,000, the best plan for CO2 is the same with the normal and cautious numbers, with or without the grant. With `--goal bills` it changes at high budgets: from £17,600 with the grant, and from £25,100 without it, the cautious numbers leave out the heat pump, because it then adds to bills.

**With cautious numbers the heat pump costs more to run.** At 2.4 units of heat for each unit of electricity, it adds £113 a year to bills instead of saving £17.

**Greedy also loses on the real data.** At £20,000 it saves 1,612 kg, against 1,947 kg for the best plan. It buys the insulation first, which leaves too little money for solar and less for the heat pump to save.

**Moving the inputs lost the checks that protected them.** The first draft of `config/` accepted two heat pumps, and claimed 2,792 kg from a home that emits 1,823 kg. The CSV loader used at the time already refused that, but the new code didn't use its check. The check moved into the config code. Insulation can't save more gas than the home burns, because each measure only saves a share of what is left.
