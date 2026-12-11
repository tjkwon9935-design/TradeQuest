"""Pure game rules for TradeQuest v6 (no Streamlit or SQLite dependency)."""

from __future__ import annotations

import random
from copy import deepcopy
from typing import Any

from core.game_data import (
    BONUS_OBJECTIVES, COMPANY_POLICIES, EVENTS, EVENT_WEIGHTS, MARKET_TRENDS,
    MONTHLY_FIXED_COSTS, SHIPPING, SUPPLIERS,
)

MASTERY_THRESHOLDS = (0, 100, 250, 500)
MASTERY_GROUPS = ("food", "beauty", "components", "lifestyle")
# Hard Mode V3: 원가·가격 협상·평가 기준을 높여 150건의 장기 운영 목표를 지원한다.
PROCUREMENT_COST_MULTIPLIER = 1.10
QUOTE_MIN_PRICE_RATIO = 0.90
QUOTE_MAX_PRICE_RATIO = 1.20
BASE_QUOTE_ACCEPTANCE = 60.0
MAX_QUOTE_ACCEPTANCE = 84.0
GRADE_THRESHOLDS = {"S": 92, "A": 84, "B": 72}
QUOTE_UNDER_TARGET_SLOPE = 120.0
QUOTE_OVER_TARGET_SLOPE = 180.0
REPUTATION_QUOTE_WEIGHT = 0.10
SALES_QUOTE_BONUS_PER_LEVEL = 2.0
MASTERY_PROBABILITY_BONUS_PER_LEVEL = 1.0


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def mastery_level_from_experience(experience: int) -> int:
    value = max(0, int(experience))
    return max(level for level, threshold in enumerate(MASTERY_THRESHOLDS, start=1) if value >= threshold)


def mastery_experience_gain(grade: str) -> int:
    return {"S": 50, "A": 40, "B": 30, "C": 20}.get(str(grade).upper(), 20)


def mastery_probability_bonus(level: int) -> float:
    """Product experience provides a small, capped proposal bonus."""
    return round(max(0, min(3, int(level) - 1)) * MASTERY_PROBABILITY_BONUS_PER_LEVEL, 1)


def monthly_market_trend(month: int) -> dict[str, Any]:
    """A deterministic monthly trend: same month always shows the same trend."""
    index = (max(1, int(month)) - 1) % len(MARKET_TRENDS)
    return deepcopy(MARKET_TRENDS[index])


def market_trend_modifier(trend: dict[str, Any] | None, product_group: str) -> float:
    if not trend:
        return 0.0
    return float(trend.get("group_modifiers", {}).get(product_group, 0))


def select_random_event(product_group: str, previous_event_id: str | None = None, rng=None) -> str:
    """Select one of ten events with product-aware weights and no immediate repeat."""
    chooser = rng or random
    event_ids = list(EVENTS)
    candidates = [event_id for event_id in event_ids if event_id != previous_event_id]
    if not candidates:
        candidates = event_ids
    weights = [float(EVENT_WEIGHTS.get(event_id, {}).get(product_group, 1.0)) for event_id in candidates]
    return chooser.choices(candidates, weights=weights, k=1)[0]


def calculate_supplier_cost(
    offer: dict[str, Any],
    supplier_code: str,
    company_policy: str = "balanced",
    mastery_level: int = 1,
) -> int:
    """Return the exact procurement cost used by both the UI and settlement."""
    if supplier_code not in SUPPLIERS:
        raise ValueError("올바른 공급업체를 선택해야 합니다.")
    policy = COMPANY_POLICIES.get(company_policy, COMPANY_POLICIES["balanced"])
    mastery_discount = min(0.03, max(0, int(mastery_level) - 1) * 0.01)
    return round(
        int(offer["base_unit_cost"]) * int(offer["quantity"])
        * PROCUREMENT_COST_MULTIPLIER
        * float(SUPPLIERS[supplier_code]["multiplier"])
        * float(policy["supplier_cost_multiplier"])
        * (1 - mastery_discount)
    )


def calculate_shipping_cost(shipping_code: str, company_policy: str = "balanced") -> int:
    """Return the exact shipping cost after the active company policy."""
    if shipping_code not in SHIPPING:
        raise ValueError("올바른 운송 방법을 선택해야 합니다.")
    policy = COMPANY_POLICIES.get(company_policy, COMPANY_POLICIES["balanced"])
    return round(int(SHIPPING[shipping_code]["cost"]) * float(policy["shipping_cost_multiplier"]))


def monthly_fixed_costs(company: dict[str, Any]) -> dict[str, int]:
    """One in-game month's office and staff costs, charged at settlement."""
    sales = max(0, int(company.get("sales_level", 0)))
    logistics = max(0, int(company.get("logistics_level", 0)))
    result = {
        "office_rent": int(MONTHLY_FIXED_COSTS["office_rent"]),
        "office_operations": int(MONTHLY_FIXED_COSTS["office_operations"]),
        "sales_salary": sales * int(MONTHLY_FIXED_COSTS["sales_salary_per_level"]),
        "logistics_salary": logistics * int(MONTHLY_FIXED_COSTS["logistics_salary_per_level"]),
    }
    result["total"] = sum(result.values())
    return result


def evaluate_bonus_objective(objective: dict[str, Any] | None, result: dict[str, Any]) -> dict[str, Any]:
    if not objective:
        return {"completed": False, "reward_cash": 0, "reward_reputation": 0}
    condition = objective.get("condition")
    if condition == "on_time":
        completed = int(result.get("days_late", 0)) == 0
    elif condition == "profit_margin_12":
        completed = float(result.get("profit_margin_pct", 0)) >= 12.0
    elif condition == "profit_margin_8":
        # 진행 중인 구버전 계약의 기존 목표는 8% 기준을 유지한다.
        completed = float(result.get("profit_margin_pct", 0)) >= 8.0
    elif condition == "quality_18":
        completed = int(result.get("quality_score", 0)) >= 18
    elif condition == "customer_17":
        # 17점은 10개 이벤트 모두에서 일반적인 경영 방침으로도 도달 가능하다.
        completed = int(result.get("customer_score", 0)) >= 17
    elif condition == "customer_18":
        # 이전 버전에서 이미 시작한 계약은 저장된 목표 기준(18점)을 유지한다.
        completed = int(result.get("customer_score", 0)) >= 18
    else:
        completed = False
    return {
        "completed": bool(completed),
        "reward_cash": int(objective.get("reward_cash", 0)) if completed else 0,
        "reward_reputation": int(objective.get("reward_reputation", 0)) if completed else 0,
    }


def buyer_counteroffer(target_unit_price: int, quote_unit_price: int, relationship_score: int) -> dict[str, Any] | None:
    """Offer a buyer-side price compromise after a rejected, moderately high quote."""
    target = int(target_unit_price)
    quote = int(quote_unit_price)
    score = int(relationship_score)
    if target <= 0 or quote <= target or quote > round(target * 1.15) or score < 40:
        return None
    factor = 0.995 if score >= 80 else 0.99 if score >= 55 else 0.98
    counter = max(1, round(target * factor))
    if counter >= quote:
        return None
    return {
        "unit_price": counter,
        "relationship_score": score,
        "message": "바이어가 주문을 진행할 수 있는 단가를 다시 제안했습니다.",
    }


def quote_probability(
    target_unit_price: int,
    quote_unit_price: int,
    reputation: int = 50,
    sales_level: int = 0,
    market_modifier: float = 0.0,
    mastery_bonus: float = 0.0,
    policy_bonus: float = 0.0,
    recovery_bonus: float = 0.0,
) -> float:
    """A visible, game-only estimate of a buyer accepting a price proposal."""
    if target_unit_price <= 0 or quote_unit_price <= 0:
        raise ValueError("가격은 0보다 커야 합니다.")
    ratio = quote_unit_price / target_unit_price
    # 목표가보다 낮게 제안해도 성사율이 급격히 치솟지 않도록 가격 민감도를 완화한다.
    price_effect = (1 - ratio) * (QUOTE_UNDER_TARGET_SLOPE if ratio <= 1 else QUOTE_OVER_TARGET_SLOPE)
    reputation_effect = (reputation - 50) * REPUTATION_QUOTE_WEIGHT
    staff_effect = sales_level * SALES_QUOTE_BONUS_PER_LEVEL
    total = BASE_QUOTE_ACCEPTANCE + price_effect + reputation_effect + staff_effect
    total += float(market_modifier) + float(mastery_bonus) + float(policy_bonus) + float(recovery_bonus)
    return round(clamp(total, 5, MAX_QUOTE_ACCEPTANCE), 1)


def resolve_quote(
    target_unit_price: int,
    quote_unit_price: int,
    reputation: int = 50,
    sales_level: int = 0,
    roll: int | None = None,
    **modifiers,
) -> dict[str, Any]:
    chance = quote_probability(target_unit_price, quote_unit_price, reputation, sales_level, **modifiers)
    actual_roll = roll if roll is not None else random.randint(1, 100)
    if not 1 <= actual_roll <= 100:
        raise ValueError("roll은 1에서 100 사이여야 합니다.")
    return {"probability": chance, "roll": actual_roll, "won": actual_roll <= chance}


def get_event(event_id: str) -> dict[str, Any]:
    try:
        return EVENTS[event_id]
    except KeyError as exc:
        raise ValueError(f"알 수 없는 이벤트입니다: {event_id}") from exc


def evaluate_contract(
    offer: dict[str, Any],
    quote_unit_price: int,
    supplier_code: str,
    shipping_code: str,
    event_choice: str,
    logistics_level: int = 0,
    company_policy: str = "balanced",
    mastery_level: int = 1,
) -> dict[str, Any]:
    """Calculate settlement using the selected offer, event, policy, and mastery."""
    if supplier_code not in SUPPLIERS:
        raise ValueError("올바른 공급업체를 선택해야 합니다.")
    if shipping_code not in SHIPPING:
        raise ValueError("올바른 운송 방법을 선택해야 합니다.")
    policy = COMPANY_POLICIES.get(company_policy, COMPANY_POLICIES["balanced"])
    supplier, shipping = SUPPLIERS[supplier_code], SHIPPING[shipping_code]
    event = get_event(offer["event_id"])
    if event_choice not in event["choices"]:
        raise ValueError("올바른 이벤트 대응을 선택해야 합니다.")
    choice = event["choices"][event_choice]

    quantity = int(offer["quantity"])
    unit_price_before_event = int(quote_unit_price)
    unit_price_multiplier = float(choice.get("unit_price_multiplier", 1.0))
    unit_price_after_event = round(unit_price_before_event * unit_price_multiplier)
    unit_price_adjustment_total = (unit_price_after_event - unit_price_before_event) * quantity
    revenue_before_event = unit_price_before_event * quantity
    revenue_after_price_adjustment = unit_price_after_event * quantity
    revenue = round(revenue_after_price_adjustment * float(choice.get("revenue_multiplier", 1.0)))
    mastery_discount = min(0.03, max(0, int(mastery_level) - 1) * 0.01)
    supplier_cost = calculate_supplier_cost(offer, supplier_code, company_policy, mastery_level)
    supplier_cost += int(choice.get("supplier_cost_delta", 0))
    shipping_cost = calculate_shipping_cost(shipping_code, company_policy)
    shipping_cost += int(choice.get("shipping_cost_delta", 0))
    event_cost = int(choice.get("cost", 0))
    total_cost = supplier_cost + shipping_cost + event_cost
    profit = revenue - total_cost

    shipping_days = max(
        1,
        int(shipping["days"]) - max(0, int(logistics_level))
        + int(choice.get("shipping_days_delta", 0)),
    )
    total_days = int(supplier["lead_days"]) + shipping_days + int(choice.get("delay", 0))
    deadline = int(offer["deadline_days"]) + int(choice.get("deadline_extension", 0)) + int(policy["delivery_bonus_days"])
    days_late = max(0, total_days - deadline)

    margin = (profit / revenue) if revenue > 0 else -1
    profit_score = int(clamp(round((margin / 0.35) * 35), 0, 35))
    delivery_score = int(clamp(25 - (days_late * 6), 0, 25))
    combined_reliability = (supplier["reliability"] * 0.65) + (shipping["reliability"] * 0.35)
    quality_score = int(clamp(
        round(combined_reliability * 0.20) + int(policy["quality_score_bonus"])
        + int(choice.get("quality_score_bonus", 0)), 0, 20
    ))
    customer_score = int(clamp(int(choice.get("customer_score", 0)) + int(policy["customer_score_bonus"]), 0, 20))
    total_score = int(clamp(profit_score + delivery_score + quality_score + customer_score, 0, 100))

    if total_score >= GRADE_THRESHOLDS["S"]:
        grade, reputation_delta = "S", max(2, int(choice.get("trust_delta", 0)) + 2)
    elif total_score >= GRADE_THRESHOLDS["A"]:
        grade, reputation_delta = "A", max(1, int(choice.get("trust_delta", 0)) + 1)
    elif total_score >= GRADE_THRESHOLDS["B"]:
        grade, reputation_delta = "B", int(choice.get("trust_delta", 0))
    else:
        grade, reputation_delta = "C", min(-1, int(choice.get("trust_delta", 0)) - 1)

    if offer.get("is_recovery"):
        reputation_delta += 1 if total_score >= 75 else 0

    return {
        "revenue": revenue, "revenue_before_event": revenue_before_event,
        "revenue_after_price_adjustment": revenue_after_price_adjustment,
        "unit_price_before_event": unit_price_before_event,
        "unit_price_after_event": unit_price_after_event,
        "unit_price_adjustment_per_unit": unit_price_after_event - unit_price_before_event,
        "unit_price_adjustment_total": unit_price_adjustment_total,
        "supplier_cost": supplier_cost, "shipping_cost": shipping_cost,
        "event_cost": event_cost, "total_cost": total_cost, "profit": profit,
        "profit_margin_pct": round(margin * 100, 1), "total_days": total_days,
        "deadline_days": deadline, "original_deadline_days": int(offer["deadline_days"]),
        "days_late": days_late, "profit_score": profit_score, "delivery_score": delivery_score,
        "quality_score": quality_score, "customer_score": customer_score, "total_score": total_score,
        "grade": grade, "reputation_delta": reputation_delta,
        "event_explanation": choice.get("explanation", "선택한 대응이 거래 결과에 반영되었습니다."),
        "supplier_name": supplier["name"], "shipping_name": shipping["name"],
        "event_title": event["title"], "company_policy": company_policy,
        "relationship_bonus": int(policy.get("relationship_bonus", 0)),
        "mastery_level": int(mastery_level), "mastery_discount_pct": round(mastery_discount * 100, 1),
    }


def build_contract_state(
    offer: dict[str, Any],
    quote_unit_price: int,
    quote_result: dict[str, Any],
    previous_event_id: str | None = None,
    company_policy: str = "balanced",
    mastery_level: int = 1,
) -> dict[str, Any]:
    """Create a durable active contract with its event, market trend and bonus objective fixed."""
    import uuid
    saved_offer = deepcopy(offer)
    event_id = select_random_event(saved_offer.get("product_group", "food"), previous_event_id)
    saved_offer["event_id"] = event_id
    objective = deepcopy(random.choice(BONUS_OBJECTIVES))
    return {
        "contract_id": uuid.uuid4().hex, "status": "active", "step": "supplier",
        "offer": saved_offer, "quote_unit_price": int(quote_unit_price),
        "quote_total": int(quote_unit_price) * int(saved_offer["quantity"]),
        "quote_probability": quote_result["probability"], "quote_roll": quote_result["roll"],
        "supplier_code": None, "shipping_code": None, "event_choice": None, "result": None,
        "event_id": event_id, "company_policy": company_policy, "mastery_level": int(mastery_level),
        "bonus_objective": objective, "counteroffer_accepted": bool(quote_result.get("counteroffer_accepted")),
    }
