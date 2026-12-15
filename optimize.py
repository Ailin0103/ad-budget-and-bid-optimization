"""Fit fixed-bid channel response curves and compare budget policies."""
import csv
import json
import math
import random
from pathlib import Path
from statistics import mean

from auction import compare as compare_bid_policies

ROOT = Path(__file__).resolve().parent
STEP = 50
BUDGET = 2000
MARGIN = 55
FLOOR = 250
CHANNELS = ("Recommendation", "Search", "Live placements")
# Maximum mean orders, saturation spend, maximum deliverable spend.
SIMULATOR = ((57, 1100, 1800), (48, 620, 1350), (24, 480, 1000))
SCENARIOS = {
    "Stable market": ((1, 1, 1), (1800, 1350, 1000)),
    "Search competition rises": ((1, 0.65, 1), (1800, 1350, 1000)),
    "Recommendation inventory contracts": ((1, 1, 1), (850, 1350, 1000)),
}


def response(spend, ceiling, scale):
    return ceiling * -math.expm1(-spend / scale)


def poisson(rng, rate):
    product = 1.0
    count = 0
    limit = math.exp(-rate)
    while product > limit:
        product *= rng.random()
        count += 1
    return max(count - 1, 0)


def fit(history):
    """Grid-search saturation scale and fit the ceiling by least squares."""
    best_error = math.inf
    best = None
    for scale in range(200, 2401, 10):
        basis = [response(spend, 1, scale) for spend, _ in history]
        ceiling = sum(x * y for x, (_, y) in zip(basis, history)) / sum(x * x for x in basis)
        error = sum((y - ceiling * x) ** 2 for x, (_, y) in zip(basis, history))
        if error < best_error:
            best_error, best = error, (ceiling, scale)
    return best


def plan(training_seed=158):
    rng = random.Random(training_seed)
    fits = []
    with (ROOT / "training.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["channel", "assigned_spend", "paid_orders"])
        for name, (ceiling, scale, cap) in zip(CHANNELS, SIMULATOR):
            # Each spend level has independent replicate days at the same bid.
            history = [(spend, poisson(rng, response(spend, ceiling, scale)))
                       for spend in range(0, cap + 1, 150) for _ in range(20)]
            writer.writerows((name, spend, orders) for spend, orders in history)
            fits.append(fit(history))

    caps = [row[2] for row in SIMULATOR]
    curve = [[response(spend, *fit_params) for spend in range(0, cap + 1, STEP)]
             for fit_params, cap in zip(fits, caps)]
    frontier = {}
    for a, order_a in enumerate(curve[0]):
        for b, order_b in enumerate(curve[1]):
            for c, order_c in enumerate(curve[2]):
                budget = STEP * (a + b + c)
                orders = order_a + order_b + order_c
                current = frontier.get(budget)
                if current is None or orders > current["orders"]:
                    frontier[budget] = {"allocation": [STEP * v for v in (a, b, c)], "orders": orders}
    return fits, frontier


def baseline(budget, weights):
    caps = [row[2] for row in SIMULATOR]
    options = (
        (a, b, budget - a - b)
        for a in range(0, caps[0] + 1, STEP)
        for b in range(0, caps[1] + 1, STEP)
        if 0 <= budget - a - b <= caps[2]
    )
    return min(options, key=lambda allocation: sum(
        (spend - budget * weight) ** 2 for spend, weight in zip(allocation, weights)
    ))


def validate(policies):
    rng = random.Random(9018)
    with (ROOT / "validation.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["scenario", "policy", "holdout_day", "planned_spend", "delivered_spend",
                         "orders", "net_contribution"])
        results = {}
        for scenario, (multipliers, capacities) in SCENARIOS.items():
            for policy, allocation in policies.items():
                delivered = [min(spend, cap) for spend, cap in zip(allocation, capacities)]
                spend = sum(delivered)
                rate = sum(response(actual, ceiling * multiplier, scale)
                           for actual, (ceiling, scale, _), multiplier
                           in zip(delivered, SIMULATOR, multipliers))
                orders = []
                for day in range(1, 1001):
                    observed = poisson(rng, rate)
                    writer.writerow([scenario, policy, day, sum(allocation), spend,
                                     observed, observed * MARGIN - spend])
                    orders.append(observed)
                average = mean(orders)
                results[scenario, policy] = (spend, average, spend / average, average * MARGIN - spend)
    return results


def main():
    fits, frontier = plan()
    policies = {
        "Current mix": baseline(BUDGET, (0.7, 0.2, 0.1)),
        "Equal split": baseline(BUDGET, (1 / 3,) * 3),
        "Optimized": frontier[BUDGET]["allocation"],
    }
    assert all(sum(values) == BUDGET for values in policies.values())
    assert frontier[BUDGET]["orders"] * MARGIN - BUDGET >= FLOOR
    results = validate(policies)
    data = {
        "step": STEP, "defaultBudget": BUDGET, "defaultMargin": MARGIN, "defaultFloor": FLOOR,
        "channels": CHANNELS, "caps": [row[2] for row in SIMULATOR], "fits": fits, "frontier": frontier,
        "auction": compare_bid_policies(poisson),
        "current": {budget: baseline(budget, (0.7, 0.2, 0.1)) for budget in frontier},
    }
    template = (ROOT / "dashboard_template.html").read_text(encoding="utf-8")
    (ROOT / "dashboard.html").write_text(
        template.replace("__PROJECT_DATA__", json.dumps(data)), encoding="utf-8"
    )
    lines = [
        "# Fixed-Bid Budget Optimization", "",
        "All data and results are synthetic. The model holds bids fixed and fits a diminishing-return "
        "spend-to-order curve separately for each channel from replicated spend levels.", "",
        f"Daily budget: {BUDGET:,}. Gross margin per paid order: {MARGIN}. Minimum daily net contribution: {FLOOR}.", "",
        "| Policy | Recommendation | Search | Live placements |",
        "| --- | ---: | ---: | ---: |",
    ]
    for policy, allocation in policies.items():
        lines.append(f"| {policy} | {' | '.join(f'{spend:,}' for spend in allocation)} |")
    lines.extend(["", "## Fitted channel response", "",
                  "The saturation scale is the spend at which the fitted curve reaches about 63% "
                  "of its asymptotic order volume. Delivery capacity is an independent planning input.", "",
                  "| Channel | Fitted order ceiling | Saturation scale | Spend capacity |",
                  "| --- | ---: | ---: | ---: |"])
    for name, (ceiling, scale), (_, _, cap) in zip(CHANNELS, fits, SIMULATOR):
        lines.append(f"| {name} | {ceiling:.2f} | {scale:,} | {cap:,} |")
    lines.extend(["", "## Holdout validation", "",
                  "Each row averages 1,000 new simulated days. Allocations are frozen before evaluation. "
                  "In the inventory shock, any amount above capacity stays unspent. Net contribution is "
                  "gross margin from orders minus delivered ad spend. The minimum contribution is a planning "
                  "constraint on the fitted expectation, so observed performance can fall below it.", "",
                  "| Scenario | Policy | Spend | Paid orders | CPA | Net contribution |",
                  "| --- | --- | ---: | ---: | ---: | ---: |"])
    for (scenario, policy), (spend, orders, cpa, contribution) in results.items():
        lines.append(f"| {scenario} | {policy} | {spend:,} | {orders:.2f} | {cpa:.2f} | {contribution:,.2f} |")
    old = results["Stable market", "Current mix"]
    optimized = results["Stable market", "Optimized"]
    lines.extend(["", f"In the stable holdout, the optimized mix changed paid orders by "
                  f"**{optimized[1] / old[1] - 1:+.1%}**, CPA by **{optimized[2] / old[2] - 1:+.1%}**, "
                  f"and mean net contribution by **{optimized[3] - old[3]:+,.2f}** per day.", "",
                  "This simulation evaluates policies inside a specified response model. It assumes independent "
                  "channel demand and a common gross margin per order. A production test needs randomized "
                  "budget changes or another credible identification strategy, plus monitoring for "
                  "interference, shifting capacity, and channel-specific margin.", ""])
    (ROOT / "results.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
