# Phase 2: Bid and Budget Optimization

This synthetic CPC auction uses inventory bands defined by a competing clearing price, available clicks, and purchase rate. A bid admits bands priced at or below it. The advertiser pays the clearing CPC, and proportional pacing reduces delivery when the channel budget binds. Higher bids can unlock more inventory while admitting less efficient clicks.

We maximize expected paid orders with a fully deliverable 2,000-unit daily budget, 55 gross margin per order, and minimum expected net contribution of 250. Budgets move in steps of 50. Bids range from 1.00 to 3.00 CPC in steps of 0.25. The bid-only arm retains the original channel budgets, and the budget-only arm retains the original bids.

| Policy | Planned spend: recommendation / search / live | Maximum CPC bids: recommendation / search / live |
| --- | --- | --- |
| Original policy | 1,400 / 400 / 200 | 2.00 / 2.00 / 2.00 |
| Budget only | 0 / 1,950 / 50 | 2.00 / 2.00 / 2.00 |
| Bid only | 1,400 / 400 / 200 | 1.50 / 1.50 / 1.00 |
| Joint optimization | 400 / 900 / 700 | 1.00 / 1.50 / 1.25 |

## Holdout results

All policies are frozen before holdout evaluation. Each scenario has 1,000 simulated days. Policies share each day's market draw and receive independent purchase draws. Spend can fall below plan when bids or inventory limit delivery. CPA is total spend divided by total orders. Floor hit rate is the share of days with realized contribution of at least 250.

| Scenario | Policy | Delivered spend | Paid orders | CPA | Net contribution | Floor hit rate |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Stable market | Original policy | 2,000.00 | 73.63 | 27.16 | 2,049.82 | 100.0% |
| Stable market | Budget only | 1,899.76 | 93.50 | 20.32 | 3,242.57 | 100.0% |
| Stable market | Bid only | 1,977.05 | 99.15 | 19.94 | 3,476.42 | 100.0% |
| Stable market | Joint optimization | 1,785.97 | 108.29 | 16.49 | 4,170.20 | 100.0% |
| Search competition rises | Original policy | 2,000.00 | 74.12 | 26.98 | 2,076.49 | 100.0% |
| Search competition rises | Budget only | 1,155.52 | 56.01 | 20.63 | 1,924.86 | 100.0% |
| Search competition rises | Bid only | 1,987.02 | 98.30 | 20.21 | 3,419.21 | 100.0% |
| Search competition rises | Joint optimization | 1,449.20 | 85.24 | 17.00 | 3,238.78 | 100.0% |
| Recommendation inventory contracts | Original policy | 1,801.98 | 67.19 | 26.82 | 1,893.36 | 100.0% |
| Recommendation inventory contracts | Budget only | 1,905.02 | 94.30 | 20.20 | 3,281.26 | 100.0% |
| Recommendation inventory contracts | Bid only | 1,261.33 | 69.65 | 18.11 | 2,569.58 | 100.0% |
| Recommendation inventory contracts | Joint optimization | 1,670.78 | 102.18 | 16.35 | 3,949.28 | 100.0% |

The auction simulator has its own response model, so compare the four policies within phase 2. The inventory bands are scenario assumptions. Production effects require observed auction data and an online policy experiment. This replay omits competitor reactions and cross-channel interference.
