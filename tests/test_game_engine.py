from core.game_data import OPPORTUNITIES
from core.game_engine import (BASE_QUOTE_ACCEPTANCE, MAX_QUOTE_ACCEPTANCE, PROCUREMENT_COST_MULTIPLIER, evaluate_contract, quote_probability, resolve_quote)


def test_discounted_quote_has_higher_win_probability_than_premium_quote():
    offer = OPPORTUNITIES[0]
    discounted = quote_probability(offer["target_unit_price"], int(offer["target_unit_price"] * 0.9))
    premium = quote_probability(offer["target_unit_price"], int(offer["target_unit_price"] * 1.1))
    assert discounted > premium


def test_quote_resolution_uses_deterministic_roll_when_supplied():
    offer = OPPORTUNITIES[0]
    result = resolve_quote(offer["target_unit_price"], offer["target_unit_price"], roll=1)
    assert result["won"] is True
    assert result["roll"] == 1


def test_quote_probability_stays_within_bounds():
    assert quote_probability(100, 1) <= 92
    assert quote_probability(100, 10_000) >= 5


def test_contract_result_is_complete_and_score_is_capped():
    offer = {**OPPORTUNITIES[0], "event_id": "port_congestion"}
    result = evaluate_contract(
        offer=offer,
        quote_unit_price=offer["target_unit_price"],
        supplier_code="premium",
        shipping_code="express",
        event_choice="priority",
    )
    assert result["revenue"] > 0
    assert result["total_cost"] > 0
    assert result["total_score"] <= 100
    assert result["total_score"] >= 0
    assert result["grade"] in {"S", "A", "B", "C"}


def test_premium_supplier_reduces_quality_risk_but_costs_more():
    offer = {**OPPORTUNITIES[0], "event_id": "port_congestion"}
    budget = evaluate_contract(offer, offer["target_unit_price"], "budget", "express", "priority")
    premium = evaluate_contract(offer, offer["target_unit_price"], "premium", "express", "priority")
    assert premium["supplier_cost"] > budget["supplier_cost"]
    assert premium["quality_score"] > budget["quality_score"]


def test_late_shipping_reduces_delivery_score():
    offer = {**OPPORTUNITIES[0], "event_id": "port_congestion"}
    fast = evaluate_contract(offer, offer["target_unit_price"], "premium", "express", "priority")
    slow = evaluate_contract(offer, offer["target_unit_price"], "budget", "economy", "ignore")
    assert fast["delivery_score"] >= slow["delivery_score"]


def test_balance_constants_match_20_hour_hard_mode_profile():
    from core.game_engine import QUOTE_MIN_PRICE_RATIO, QUOTE_MAX_PRICE_RATIO, GRADE_THRESHOLDS
    from core import growth
    assert BASE_QUOTE_ACCEPTANCE == 60.0
    assert MAX_QUOTE_ACCEPTANCE == 84.0
    assert PROCUREMENT_COST_MULTIPLIER == 1.10
    assert QUOTE_MIN_PRICE_RATIO == 0.90
    assert QUOTE_MAX_PRICE_RATIO == 1.20
    assert GRADE_THRESHOLDS == {"S": 92, "A": 84, "B": 72}
    assert growth.REPUTATION_GAIN_MULTIPLIER == 0.20
    assert growth.GRADE_DELTA == {"S": 4, "A": 3, "B": 2, "C": -5}
    assert growth.LOST_QUOTE_REPUTATION_PENALTY == 1
    assert growth.LOST_QUOTE_RELATIONSHIP_PENALTY == 2
    assert growth.RECONTRACT_MIN_SCORE == 65
    assert growth.RANK_RULES == {2: (12, 52, 1_500_000), 3: (54, 65, 16_000_000), 4: (150, 88, 95_000_000)}
