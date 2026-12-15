# Fixed-Bid Budget Optimization

All data and results are synthetic. The model holds bids fixed and fits a diminishing-return spend-to-order curve separately for each channel from replicated spend levels.

Daily budget: 2,000. Gross margin per paid order: 55. Minimum daily net contribution: 250.

| Policy | Recommendation | Search | Live placements |
| --- | ---: | ---: | ---: |
| Current mix | 1,400 | 400 | 200 |
| Equal split | 650 | 650 | 700 |
| Optimized | 850 | 750 | 400 |

## Fitted channel response

The saturation scale is the spend at which the fitted curve reaches about 63% of its asymptotic order volume. Delivery capacity is an independent planning input.

| Channel | Fitted order ceiling | Saturation scale | Spend capacity |
| --- | ---: | ---: | ---: |
| Recommendation | 54.71 | 1,000 | 1,800 |
| Search | 47.04 | 600 | 1,350 |
| Live placements | 24.89 | 530 | 1,000 |

## Holdout validation

Each row averages 1,000 new simulated days. Allocations are frozen before evaluation. In the inventory shock, any amount above capacity stays unspent. Net contribution is gross margin from orders minus delivered ad spend. The minimum contribution is a planning constraint on the fitted expectation, so observed performance can fall below it.

| Scenario | Policy | Spend | Paid orders | CPA | Net contribution |
| --- | --- | ---: | ---: | ---: | ---: |
| Stable market | Current mix | 2,000 | 71.71 | 27.89 | 1,943.83 |
| Stable market | Equal split | 2,000 | 75.03 | 26.66 | 2,126.65 |
| Stable market | Optimized | 2,000 | 77.70 | 25.74 | 2,273.72 |
| Search competition rises | Current mix | 2,000 | 63.80 | 31.35 | 1,508.78 |
| Search competition rises | Equal split | 2,000 | 63.96 | 31.27 | 1,517.97 |
| Search competition rises | Optimized | 2,000 | 66.56 | 30.05 | 1,661.07 |
| Recommendation inventory contracts | Current mix | 1,450 | 61.50 | 23.58 | 1,932.45 |
| Recommendation inventory contracts | Equal split | 2,000 | 74.88 | 26.71 | 2,118.45 |
| Recommendation inventory contracts | Optimized | 2,000 | 77.65 | 25.76 | 2,270.53 |

In the stable holdout, the optimized mix changed paid orders by **+8.4%**, CPA by **-7.7%**, and mean net contribution by **+329.89** per day.

This simulation evaluates policies inside a specified response model. It assumes independent channel demand and a common gross margin per order. A production test needs randomized budget changes or another credible identification strategy, plus monitoring for interference, shifting capacity, and channel-specific margin.
