"""Compare budget and CPC bid policies with stylized second-price auctions."""
import csv
import itertools
import math
import random
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
CHANNELS = ("Recommendation", "Search", "Live placements")
BUDGET, STEP, MARGIN, FLOOR = 2000, 50, 55, 250
CURRENT_BUDGET = (1400, 400, 200)
CURRENT_BIDS = (200, 200, 200)
BIDS = (100, 125, 150, 175, 200, 225, 250, 275, 300)
# Clearing CPC in cents, available clicks, and paid orders per click.
INVENTORY = (
    ((90, 650, .048), (130, 700, .043), (180, 650, .038), (235, 440, .029), (280, 400, .024)),
    ((100, 320, .082), (145, 410, .077), (190, 560, .070), (225, 430, .055), (270, 350, .043)),
    ((75, 360, .060), (120, 390, .054), (170, 410, .046), (220, 460, .034), (265, 360, .026)),
)
SCENARIOS = {
    "Stable market": ((1, 1, 1), (1, 1, 1)),
    "Search competition rises": ((1, 1.32, 1), (1, 1, 1)),
    "Recommendation inventory contracts": ((1, 1, 1), (.45, 1, 1)),
}


def delivery(channel, budget, bid, price_factor=1.0, volume_factor=1.0):
    eligible = [(price * price_factor / 100, clicks * volume_factor, rate)
                for price, clicks, rate in INVENTORY[channel] if price * price_factor <= bid + 1e-9]
    full_spend = sum(price * clicks for price, clicks, _ in eligible)
    if full_spend == 0:
        return 0.0, 0.0
    spend = min(full_spend, budget)
    pacing = spend / full_spend
    return spend, pacing * sum(clicks * rate for _, clicks, rate in eligible)


def optimize(move_budget, move_bid):
    """Maximize expected orders over bids and spend in the base market."""
    choices = []
    for channel, (current_budget, bid) in enumerate(zip(CURRENT_BUDGET, CURRENT_BIDS)):
        budgets = range(0, BUDGET + 1, STEP) if move_budget else (current_budget,)
        bids = BIDS if move_bid else (bid,)
        available = {}
        for budget in budgets:
            viable = []
            for candidate in bids:
                spend, orders = delivery(channel, budget, candidate)
                if math.isclose(spend, budget, abs_tol=1e-8):
                    viable.append((orders, candidate))
            if viable:
                available[budget] = max(viable, key=lambda item: (item[0], -item[1]))
        choices.append(available)
    best = None
    for a, b in itertools.product(choices[0], choices[1]):
        c = BUDGET - a - b
        if c not in choices[2]:
            continue
        response = [options[spend] for options, spend in zip(choices, (a, b, c))]
        orders = sum(item[0] for item in response)
        if best is None or orders > best[0] + 1e-9:
            best = (orders, (a, b, c), tuple(item[1] for item in response))
    if best is None or best[0] * MARGIN - BUDGET < FLOOR:
        raise ValueError("No fully deliverable policy in this arm meets the contribution floor")
    return best[1], best[2]


def compare(poisson):
    """Freeze policies, then evaluate on common holdout market draws."""
    arms = {
        "Original policy": (CURRENT_BUDGET, CURRENT_BIDS),
        "Budget only": optimize(True, False),
        "Bid only": optimize(False, True),
        "Joint optimization": optimize(True, True),
    }
    assert sum(arms["Joint optimization"][0]) == BUDGET
    market_rng = random.Random(1283)
    order_rng = random.Random(5810)
    metrics = {}
    with (ROOT / "auction_holdout.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["scenario", "day", "policy", "planned_spend", "delivered_spend",
                         "paid_orders", "contribution"])
        for scenario, (prices, volumes) in SCENARIOS.items():
            days = {name: [] for name in arms}
            for day in range(1, 1001):
                # Common price and inventory shocks across policies within each day.
                market = [(p * market_rng.uniform(.94, 1.06), v * market_rng.uniform(.90, 1.10))
                          for p, v in zip(prices, volumes)]
                for name, (budgets, bids) in arms.items():
                    outcome = [delivery(i, budget, bid, *market[i])
                               for i, (budget, bid) in enumerate(zip(budgets, bids))]
                    spend = sum(row[0] for row in outcome)
                    orders = poisson(order_rng, sum(row[1] for row in outcome))
                    contribution = MARGIN * orders - spend
                    days[name].append((spend, orders, contribution))
                    writer.writerow([scenario, day, name, BUDGET, f"{spend:.4f}", orders, f"{contribution:.4f}"])
            metrics[scenario] = {}
            for name, rows in days.items():
                spend, orders, contribution = map(mean, zip(*rows))
                metrics[scenario][name] = {
                    "spend": spend, "orders": orders, "cpa": spend / orders,
                    "contribution": contribution,
                    "floorHit": mean(row[2] >= FLOOR for row in rows),
                }
    write_report(arms, metrics)
    return {"arms": arms, "scenarios": metrics, "budget": BUDGET, "margin": MARGIN, "floor": FLOOR}


def write_report(arms, metrics):
    lines = [
        "# Phase 2: Bid and Budget Optimization", "",
        "This synthetic CPC auction uses inventory bands defined by a competing clearing price, available "
        "clicks, and purchase rate. A bid admits bands priced at or below it. The advertiser pays the "
        "clearing CPC, and proportional pacing reduces delivery when the channel budget binds. "
        "Higher bids can unlock more inventory while admitting less efficient clicks.", "",
        "We maximize expected paid orders with a fully deliverable 2,000-unit daily budget, "
        "55 gross margin per order, and minimum expected net contribution of 250. "
        "Budgets move in steps of 50. Bids range from 1.00 to 3.00 CPC in steps of 0.25. "
        "The bid-only arm retains the original channel budgets, and the budget-only arm retains the original bids.", "",
        "| Policy | Planned spend: recommendation / search / live | Maximum CPC bids: recommendation / search / live |",
        "| --- | --- | --- |",
    ]
    for name, (allocation, bids) in arms.items():
        spend_text = " / ".join(f"{spend:,}" for spend in allocation)
        bid_text = " / ".join(f"{bid / 100:.2f}" for bid in bids)
        lines.append(f"| {name} | {spend_text} | {bid_text} |")
    lines.extend([
        "", "## Holdout results", "",
        "All policies are frozen before holdout evaluation. Each scenario has 1,000 simulated days. "
        "Policies share each day's market draw and receive independent purchase draws. "
        "Spend can fall below plan when bids or inventory limit delivery. CPA is total spend divided by total "
        "orders. Floor hit rate is the share of days with realized contribution of at least 250.", "",
        "| Scenario | Policy | Delivered spend | Paid orders | CPA | Net contribution | Floor hit rate |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ])
    for scenario, policies in metrics.items():
        for name, row in policies.items():
            lines.append(
                f"| {scenario} | {name} | {row['spend']:,.2f} | {row['orders']:.2f} | "
                f"{row['cpa']:.2f} | {row['contribution']:,.2f} | {row['floorHit']:.1%} |"
            )
    lines.extend([
        "", "The auction simulator has its own response model, so compare the four policies within phase 2. "
        "The inventory bands are scenario assumptions. Production effects require observed auction data "
        "and an online policy experiment. This replay omits competitor reactions and cross-channel interference.", "",
    ])
    (ROOT / "auction_results.md").write_text("\n".join(lines), encoding="utf-8")
