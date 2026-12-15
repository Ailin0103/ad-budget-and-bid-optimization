# Ad Budget and Bid Optimization

**Business question:** With bids and total daily budget fixed, how should an advertiser distribute spend across recommendation, search, and live placements to maximize expected paid orders while meeting a net contribution floor and channel capacities?

[Open the interactive dashboard](dashboard.html) for projected allocations, orders, CPA, and contribution under adjustable business constraints. See [holdout results](results.md) for comparisons with the current mix and an equal split.

## Reproduce

Requires Python 3.10+ with its standard library.

```bash
python3 optimize.py
```

The command regenerates both phases, including `training.csv`, `validation.csv`, `auction_holdout.csv`, both reports, and the offline dashboard. Open `dashboard.html` in a browser.

## How it works

1. Simulate replicated spend levels at fixed bids, then fit a saturating response curve for paid orders in each channel. The simulator assigns spend directly, so this exercise does not address confounding in historical auction data.
2. Enumerate every capacity-feasible three-channel allocation in increments of 50. For each fully spent budget, retain the allocation with the most expected orders. With a common positive gross margin per order, the same allocation maximizes contribution. If this allocation cannot meet the contribution floor, none can at that budget.
3. Freeze all policies and evaluate them on fresh synthetic outcomes in a stable market, under increased search competition, and with lower recommendation capacity. The inventory shock explicitly allows underspend. Plans are not reoptimized after the shock.
4. Load the same precomputed budget frontier into the English dashboard. Its numbers are fitted projections. The report contains separately simulated holdout outcomes.

All data is synthetic. The model assumes separate channel responses and no auction simulation. It evaluates an advertiser's allocation, rather than category-level ad penetration.

## Phase 2: CPC bids and budgets

The [auction experiment](auction_results.md) compares the original policy, budget-only optimization, bid-only optimization, and joint optimization under the same planned budget. The auction model offers click inventory at simulated clearing prices. Bids determine which inventory is eligible, and the channel budgets pace delivery. All policies are frozen before evaluation on common market shocks.

Use the dashboard's scenario selector to compare holdout outcomes. Use the policy selector to inspect the corresponding bids and budgets. The fixed-bid planner below remains adjustable. The two phases use different response models. Compare strategies within each phase.
