"""20-hour progression Monte Carlo using the current TradeQuest game rules.

This is a balance aid, not a prediction of every player's behavior. It models
one deliberate play policy: prioritize first-time buyers, then regular reorders,
recontracts, and finally relationship-recovery offers. A rejected quote costs
reputation and buyer relationship; the simulated player retries with measured
price concessions down to the in-game 90% floor.

Run from the project root:
    PYTHONPATH=. python tools/simulate_progression.py --runs 500
"""
from __future__ import annotations

import argparse
import random
import statistics
from collections import defaultdict

from core import game_engine, growth
from core.game_data import OPPORTUNITIES, EVENTS, BONUS_OBJECTIVES, UPGRADES

SCENARIOS = {
    "균형형·직원 없음": ("balanced", "economy", 0, 0),
    "균형형·영업 1레벨": ("balanced", "economy", 1, 0),
    "균형형·직원 2종": ("balanced", "economy", 1, 1),
    "가성비 공급사": ("budget", "economy", 0, 0),
    "프리미엄 공급사": ("premium", "economy", 0, 0),
}


def build_available_offer(template: dict, state: dict, month: int) -> dict | None:
    score = int(state["relationship"])
    settled = int(state["settled"])
    cycle_reorders = int(state["cycle_reorders"])
    recontract_count = int(state["recontract_count"])

    if settled == 0:
        if score < growth.REORDER_MIN_SCORE[1]:
            return growth.build_recovery_offer(template, score, settled, next_repeat_number=1)
        return {
            **template, "source_offer_id": template["id"], "buyer_id": template["id"],
            "repeat_number": 0, "is_recovery": False, "is_recontract": False,
            "offer_type": "new",
        }

    if cycle_reorders >= growth.REORDERS_PER_CYCLE:
        ready_month = state.get("next_recontract_month")
        if ready_month is not None and month < int(ready_month):
            return None
        if score < growth.RECONTRACT_MIN_SCORE:
            return growth.build_recovery_offer(template, score, settled, next_repeat_number=0)
        return growth.build_recontract_offer(template, recontract_count + 1, score)

    next_repeat = cycle_reorders + 1
    required_score = growth.REORDER_MIN_SCORE[next_repeat]
    if score < required_score:
        return growth.build_recovery_offer(template, score, settled, next_repeat_number=next_repeat)
    return growth.build_reorder(template, next_repeat, score, recontract_count=recontract_count)


def simulate_one(seed: int, scenario: tuple, minutes_per_deal: float, max_deals: int = 240) -> dict:
    rng = random.Random(seed)
    supplier_code, shipping_code, sales_level, logistics_level = scenario

    rank = 1
    reputation = 50
    cash = 15_000_000
    cumulative_net_profit = 0
    current_month = 1
    settled_deals = 0
    failed_quotes = 0
    completed_reorders = 0
    recontracts = 0
    recoveries = 0
    min_cash = cash
    previous_event = None
    mastery_exp = {group: 0 for group in game_engine.MASTERY_GROUPS}
    monthly_cost = game_engine.monthly_fixed_costs({
        "sales_level": sales_level, "logistics_level": logistics_level,
    })["total"]

    upgrade_cost = (
        sales_level * int(UPGRADES["sales"]["cost"])
        + logistics_level * int(UPGRADES["logistics"]["cost"])
    )
    cash -= upgrade_cost
    min_cash = cash

    buyers = {
        offer["id"]: {
            "relationship": growth.INITIAL_RELATIONSHIP,
            "settled": 0,
            "cycle_reorders": 0,
            "recontract_count": 0,
            "next_recontract_month": None,
        }
        for offer in OPPORTUNITIES
    }
    milestones = {1: (0, cumulative_net_profit, reputation, cash)}

    while settled_deals < max_deals and rank < 4:
        fresh, repeats, recontract_offers, recovery_offers = [], [], [], []
        for template in OPPORTUNITIES:
            if int(template.get("required_rank", 1)) > rank:
                continue
            buyer_state = buyers[template["id"]]
            offer = build_available_offer(template, buyer_state, current_month)
            if offer is None:
                continue
            if offer.get("is_recovery"):
                recovery_offers.append((template, offer))
            elif offer.get("is_recontract"):
                recontract_offers.append((template, offer))
            elif buyer_state["settled"] == 0:
                fresh.append((template, offer))
            else:
                repeats.append((template, offer))

        # Encourage exploration first, then grow existing partnerships. Recontracts
        # become a normal source of work after the 18 initial buyer cycles are used.
        queue = fresh or repeats or recontract_offers or recovery_offers
        if not queue:
            break
        template, offer = queue[0]
        buyer_state = buyers[template["id"]]
        accepted = False
        mastery_level = game_engine.mastery_level_from_experience(
            mastery_exp.get(offer.get("product_group", "food"), 0)
        )
        trend = game_engine.monthly_market_trend(current_month)
        market_modifier = game_engine.market_trend_modifier(trend, offer.get("product_group", "food"))
        company_policy = "balanced"

        for attempt in range(8):
            discount = min(1.0 - game_engine.QUOTE_MIN_PRICE_RATIO, attempt * 0.02)
            quote = max(1, round(int(offer["target_unit_price"]) * (1 - discount)))
            chance = game_engine.quote_probability(
                offer["target_unit_price"], quote, reputation, sales_level,
                market_modifier=market_modifier,
                mastery_bonus=game_engine.mastery_probability_bonus(mastery_level),
                policy_bonus=0,
                recovery_bonus=8 if offer.get("is_recovery") else 0,
            )
            if rng.randint(1, 100) <= chance:
                accepted = True
                break
            failed_quotes += 1
            reputation = max(0, reputation - growth.LOST_QUOTE_REPUTATION_PENALTY)
            buyer_state["relationship"] = max(
                0, buyer_state["relationship"] - growth.LOST_QUOTE_RELATIONSHIP_PENALTY
            )
        if not accepted:
            # The offer remains available to the player. A poor run can stop here;
            # it is counted as a failed progression path rather than silently reset.
            break

        event_id = game_engine.select_random_event(
            offer.get("product_group", "food"), previous_event, rng
        )
        previous_event = event_id
        offer = {**offer, "event_id": event_id}
        event = EVENTS[event_id]
        mastery_level = game_engine.mastery_level_from_experience(
            mastery_exp.get(offer.get("product_group", "food"), 0)
        )
        choices = [
            game_engine.evaluate_contract(
                offer, quote, supplier_code, shipping_code, choice_code,
                logistics_level=logistics_level,
                company_policy=company_policy,
                mastery_level=mastery_level,
            )
            for choice_code in event["choices"]
        ]
        result = max(choices, key=lambda value: (value["total_score"], value["profit"]))
        bonus = game_engine.evaluate_bonus_objective(rng.choice(BONUS_OBJECTIVES), result)

        rep_delta_raw = int(result["reputation_delta"]) + int(bonus["reward_reputation"])
        if rep_delta_raw > 0:
            rep_delta = growth.scale_reputation_delta(rep_delta_raw)
        else:
            rep_delta = rep_delta_raw
        reputation = max(0, min(100, reputation + rep_delta))

        before_relationship = int(buyer_state["relationship"])
        after_relationship = growth.relationship_after(
            before_relationship, result["grade"], int(result["days_late"]) > 0
        )
        after_relationship = min(100, after_relationship + int(result.get("relationship_bonus", 0)))
        is_recovery = bool(offer.get("is_recovery"))
        is_recontract = bool(offer.get("is_recontract"))
        if is_recovery:
            after_relationship = min(100, after_relationship + growth.RECOVERY_RELATIONSHIP_BONUS)
            recoveries += 1

        if is_recontract:
            buyer_state["recontract_count"] = max(
                buyer_state["recontract_count"], int(offer.get("recontract_number", 1))
            )
            buyer_state["cycle_reorders"] = 0
            buyer_state["next_recontract_month"] = None
            recontracts += 1
        elif int(offer.get("repeat_number", 0) or 0) > 0 and not is_recovery:
            buyer_state["cycle_reorders"] = min(
                growth.REORDERS_PER_CYCLE, buyer_state["cycle_reorders"] + 1
            )
            completed_reorders += 1
            if buyer_state["cycle_reorders"] >= growth.REORDERS_PER_CYCLE:
                # Repository increments current_month before assigning cooldown.
                buyer_state["next_recontract_month"] = (
                    current_month + 1 + growth.RECONTRACT_COOLDOWN_MONTHS
                )

        buyer_state["settled"] += 1
        buyer_state["relationship"] = after_relationship

        trade_net = int(result["profit"]) + int(bonus["reward_cash"]) - monthly_cost
        cash += trade_net
        cumulative_net_profit += int(result["profit"]) - monthly_cost + int(bonus["reward_cash"])
        min_cash = min(min_cash, cash)
        mastery_exp[offer.get("product_group", "food")] += game_engine.mastery_experience_gain(result["grade"])
        settled_deals += 1
        current_month += 1

        new_rank = growth.next_rank_level(rank, settled_deals, reputation, cumulative_net_profit)
        if new_rank > rank:
            rank = new_rank
            milestones[rank] = (settled_deals, cumulative_net_profit, reputation, cash)

    return {
        "rank": rank,
        "deals": settled_deals,
        "hours": settled_deals * minutes_per_deal / 60,
        "profit": cumulative_net_profit,
        "reputation": reputation,
        "cash": cash,
        "min_cash": min_cash,
        "failed_quotes": failed_quotes,
        "reorders": completed_reorders,
        "recontracts": recontracts,
        "recoveries": recoveries,
        "milestones": milestones,
    }


def summarize(name: str, scenario: tuple, results: list[dict], runs: int, minutes_per_deal: float) -> None:
    reached = [item for item in results if item["rank"] >= 4]
    print(f"\n[{name}] supplier/shipping/staff={scenario}")
    print(f"  Lv.4 reach: {len(reached)}/{runs} ({len(reached) / runs * 100:.1f}%)")
    print(
        f"  settlements: median {statistics.median(x['deals'] for x in results):.0f} / "
        f"avg {statistics.mean(x['deals'] for x in results):.1f}"
    )
    print(
        f"  estimated playtime: median {statistics.median(x['hours'] for x in results):.1f}h "
        f"(at {minutes_per_deal:g} min per settlement)"
    )
    print(
        f"  net profit avg {statistics.mean(x['profit'] for x in results):,.0f}원 | "
        f"cash avg {statistics.mean(x['cash'] for x in results):,.0f}원 | "
        f"min cash avg {statistics.mean(x['min_cash'] for x in results):,.0f}원"
    )
    print(
        f"  reputation avg {statistics.mean(x['reputation'] for x in results):.1f} | "
        f"failed quotes avg {statistics.mean(x['failed_quotes'] for x in results):.1f} | "
        f"reorders avg {statistics.mean(x['reorders'] for x in results):.1f} | "
        f"recontracts avg {statistics.mean(x['recontracts'] for x in results):.1f}"
    )
    for level in (2, 3, 4):
        reached_level = [item["milestones"][level][0] for item in results if level in item["milestones"]]
        if reached_level:
            print(f"  Lv.{level} median: {statistics.median(reached_level):.0f} settlements")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=500)
    parser.add_argument("--minutes-per-deal", type=float, default=8.0)
    parser.add_argument("--max-deals", type=int, default=240)
    parser.add_argument("--scenarios", nargs="*", choices=tuple(SCENARIOS), default=list(SCENARIOS))
    args = parser.parse_args()

    runs = max(100, min(20_000, args.runs))
    minutes = max(1.0, min(60.0, args.minutes_per_deal))
    max_deals = max(150, min(500, args.max_deals))
    print(
        f"TradeQuest 20-hour Hard Mode V3 · {runs:,} runs per scenario · "
        f"rank rules={growth.RANK_RULES} · target time=20h"
    )
    print(
        "Model: 18 buyers, 3 reorders per cycle, 2-month cooldown, unlimited "
        "recontracts, random weighted events, monthly costs, quote rejection penalties."
    )
    for name in args.scenarios:
        scenario = SCENARIOS[name]
        results = [simulate_one(seed, scenario, minutes, max_deals=max_deals) for seed in range(runs)]
        summarize(name, scenario, results, runs, minutes)


if __name__ == "__main__":
    main()
