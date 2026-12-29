# Where the numbers come from

The planner reads its numbers from [config/](../config). This page shows where they came from and checks the sums by hand. `measures.csv` holds the results of those sums.

The home is a gas-heated, three-bedroom semi in Great Britain, using 10,000 kWh of gas a year. That is the [2024 median for England and Wales](https://assets.publishing.service.gov.uk/media/6a2925376d178a6fb7e31fe8/NEED-report-june-2026.pdf). Sources were checked on 25 December 2026.

## Taken from a source

| Measure | Cost | Bill saving a year | Source |
| --- | --- | --- | --- |
| Loft insulation, from none to 270 mm | £750 | £190 | [Energy Saving Trust](https://energysavingtrust.org.uk/advice/roof-and-loft-insulation/) |
| Cavity wall insulation | £2,200 | £200 | [Energy Saving Trust](https://energysavingtrust.org.uk/advice/cavity-wall-insulation/) |
| Floor insulation | £2,300, middle of £1,400 to £3,200 | £55 | [Energy Saving Trust](https://energysavingtrust.org.uk/advice/floor-insulation/) |
| Draught-proofing | £250 | £55 | [Energy Saving Trust](https://energysavingtrust.org.uk/advice/draught-proofing/) |
| Air source heat pump | £12,000, before any grant | worked out below | [Energy Saving Trust](https://energysavingtrust.org.uk/renewable-energy/heat/air-source-heat-pumps) |
| Solar panels, 4.5 kWp | £7,600 | £255, middle of its £180 Scotland and £330 South of England examples | [Energy Saving Trust](https://energysavingtrust.org.uk/advice/solar-panels/) |

Lifetimes are from [Ofgem's ECO3 measures table](https://www.ofgem.gov.uk/sites/default/files/2021-06/eco3_measures_table_v3.8_0.pdf), which belongs to an older scheme.

| Input | Main file | Low file | Source |
| --- | --- | --- | --- |
| Gas price | 7.97p per kWh | 10.96p per kWh | [Price cap](https://www.theenergyshop.com/articles/energy-price-cap), Oct to Dec 2026 and Jan to Mar 2027 |
| Electricity price | 26.32p per kWh | same as main | As above |
| Gas emissions | 0.18231 kg per kWh | same | [2026 factors, as republished here](https://energycount.co.uk/reference/carbon-factors/) |
| Electricity generated | 0.13096 kg per kWh | same | As above |
| Grid losses | 0.01299 kg per kWh | same | As above |
| Heat pump efficiency (SPF) | 2.8 | 2.4 | [Field trial median](https://es.catapult.org.uk/news/heat-pumps-shown-to-be-three-times-more-efficient-than-gas-boilers/); the low value is about what an older trial found |
| Boiler efficiency | 83% | same | [Field trial](https://assets.publishing.service.gov.uk/media/5a78c2b0ed915d042206520a/1149-condensing-boilers.pdf) |
| Solar output (load factor) | 10.1% | 9.0% | [2025/26 median and weighted mean](https://assets.publishing.service.gov.uk/media/6b225d7ee5a4867a05ed2702/Feed-in_Tariff_load_factor_analysis_2025-26.pdf) |

## Worked out from those

**Insulation and draught-proofing:** bill saving ÷ gas price × gas emissions.
Loft: £190 ÷ £0.0797 = 2,384 kWh, which is 23.84% of the home's gas. 2,384 × 0.18231 = 435 kg a year.

**Heat pump:** gas avoided minus electricity used.

- Heat needed: 10,000 kWh of gas × 0.83 = 8,300 kWh
- Electricity: 8,300 ÷ 2.8 = 2,964 kWh
- CO2: 10,000 × 0.18231 − 2,964 × (0.13096 + 0.01299) = 1,396 kg a year
- Bills: 10,000 × £0.0797 − 2,964 × £0.2632 = £17 a year

**Solar:** 4.5 kW × 8,760 hours × 0.101 = 3,981 kWh. 3,981 × 0.13096 = 521 kg a year. The £255 bill saving is £255 ÷ 3,981 = 6.4p for each kWh made.

`measures_low.csv` repeats the CO2 sums with the low column. Bill savings are the same in both files.

## How savings combine

The `type` column says how a measure behaves next to others. `insulation` cuts the gas the home needs, `heating` replaces the gas that is left, and `other` doesn't affect the rest. The home's gas emits 10,000 × 0.18231 = 1,823 kg a year.

## Weak points

- Energy Saving Trust doesn't say which gas price its savings use. A higher price means fewer kWh behind the same £ saving, so less CO2.
- It publishes 180 kg for floor insulation and about a tonne for solar. The sums above give 126 kg and 521 kg. One method is used for every measure so that they can be compared.
- The heat pump figures assume all the gas is replaced, including any used for cooking. The saved gas standing charge is left out.
- The emissions factors and price cap rates come from secondary sites. Check them against the official GOV.UK and Ofgem tables.
