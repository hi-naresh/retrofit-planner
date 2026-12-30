# Where the numbers come from

Every number in [config/](config) has a link to its source beside it. This page works the savings out by hand, so that they can be checked. Sources were checked on 29 December 2026.

The home is a gas-heated, three-bedroom semi in Great Britain, using 10,000 kWh of gas a year.

## The sums

| Measure | Normal | Cautious |
| --- | --- | --- |
| Loft insulation | 435 kg, £190 | 316 kg, £138 |
| Cavity wall insulation | 457 kg, £200 | 333 kg, £145 |
| Floor insulation | 126 kg, £55 | 92 kg, £40 |
| Draught-proofing | 126 kg, £55 | 92 kg, £40 |
| Air source heat pump | 1,396 kg, £17 | 1,325 kg, -£113 |
| Solar panels | 521 kg, £255 | 465 kg, £227 |

**Insulation and draught-proofing:** bill saving ÷ gas price gives the gas saved.

- Loft: £190 ÷ £0.0797 = 2,384 kWh, which is 23.84% of the home's gas. 2,384 × 0.18231 = 435 kg a year.
- Cautious: £190 ÷ £0.1096 = 1,734 kWh, or 17.34%. That is 316 kg, and 1,734 × £0.0797 = £138 a year at today's price.

**Heat pump:** gas avoided minus electricity used.

- Heat needed: 10,000 kWh of gas × 0.83 = 8,300 kWh
- Electricity: 8,300 ÷ 2.8 = 2,964 kWh
- CO2: 10,000 × 0.18231 − 2,964 × (0.13096 + 0.01299) = 1,396 kg a year
- Bills: 10,000 × £0.0797 − 2,964 × £0.2632 = £17 a year
- Cautious: 8,300 ÷ 2.4 = 3,458 kWh. That saves 1,325 kg, but adds £113 a year to bills.

**Solar:** 4.5 kW × 8,760 hours × 0.101 = 3,981 kWh. 3,981 × 0.13096 = 521 kg a year. The £255 bill saving is £255 ÷ 3,981 = 6.4p for each kWh made. Cautious: a load factor of 0.09 makes 3,548 kWh, for 465 kg and £227.

## What the cautious numbers are

They are our choices from published figures, not one official estimate:

- **Heat pump:** the median in an older field trial.
- **Solar:** the weighted mean instead of the median, from the same report.
- **Insulation:** Energy Saving Trust doesn't say which gas price its savings use. If it was higher, the same £ saving means less gas, so we use January's higher price.

## How savings combine

The `type` says how a measure behaves next to others. `insulation` cuts the gas the home needs, `heating` replaces the gas that is left, and `solar` doesn't affect the rest. The home's gas emits 10,000 × 0.18231 = 1,823 kg a year.

Each insulation measure saves its percentage of the gas the others leave. The support is the government's [2014 study of real homes](https://assets.publishing.service.gov.uk/media/5a7ee01fed915d74e6227043/National_Energy_Efficiency_Data-Framework_2014.pdf), pages 20 to 25. These are its median savings:

| Measures | Added | One after the other | Measured together |
| --- | ---: | ---: | ---: |
| Cavity walls (9.2%), loft (2.8%) | 12.0% | 11.7% | 11.8% |
| Cavity walls, loft, new boiler (9.6%) | 21.6% | 20.2% | 19.7% |

It isn't proof. The report calls its boiler figures provisional, which affects the second row. The mean savings for walls and loft go the other way (7.7% + 2.0% = 9.7%, but 10.6% together), and the study's first results for 2010 did too. The savings are also much smaller than ours.

## Weak points

- Energy Saving Trust publishes 180 kg for floor insulation. The sum above gives 126 kg. One method is used for every measure so that they can be compared.
- It gives £12,000 as a typical heat pump cost, but doesn't say whether that is before the grant. We take it as before. The scheme's own average is higher: £13,441 before the grant, in [Ofgem's 2025 to 2026 annual report](https://www.ofgem.gov.uk/sites/default/files/2026-07/BUS_Annual_Report_2025-26-20260730085029.pdf).
- Lifetimes come from a table for an older government scheme.
- The gas emissions figure was read on two sites that republish the government table, [EnergyCount](https://energycount.co.uk/reference/carbon-factors/) and [GreenCalculus](https://greencalculus.com/data/defra-emission-factors/), not in the spreadsheet itself.
- The electricity price has no VAT, which is off bills only until 31 March 2027.
- The heat pump figures assume all the gas is replaced, including any used for cooking. The saved gas standing charge is left out.
