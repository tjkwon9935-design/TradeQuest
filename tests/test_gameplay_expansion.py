import random

from core import game_engine, growth
from core.game_data import BONUS_OBJECTIVES, COMPANY_POLICIES, EVENTS, MARKET_TRENDS, OPPORTUNITIES
from database import repository as repo


def configure_temp_db(monkeypatch, tmp_path):
    monkeypatch.setattr(repo, "DATA_DIR", tmp_path)
    monkeypatch.setattr(repo, "DB_PATH", tmp_path / "tradequest_test.db")
    repo.init_db()


def make_state(offer, company_policy="balanced"):
    company = repo.get_company()
    level = repo.get_product_mastery_level(offer.get("product_group", "food"))
    return game_engine.build_contract_state(
        offer,
        int(offer["target_unit_price"]),
        {"probability": 72.0, "roll": 1, "won": True},
        previous_event_id=repo.get_last_event_id(),
        company_policy=company_policy,
        mastery_level=level,
    )


def best_result(state):
    event = EVENTS[state["offer"]["event_id"]]
    results = [
        game_engine.evaluate_contract(
            state["offer"], state["quote_unit_price"], "premium", "express", choice
        )
        for choice in event["choices"]
    ]
    return max(results, key=lambda result: result["total_score"])


def settle_offer(offer):
    state = make_state(offer)
    assert repo.create_active_contract(state)
    return state, repo.settle_contract(state, best_result(state))


def test_event_catalog_has_ten_events_and_random_selector_avoids_immediate_repeat():
    assert len(EVENTS) == 10
    assert len(MARKET_TRENDS) >= 5

    class LastCandidate:
        @staticmethod
        def choices(population, weights, k):
            return [population[-1]]

    selected = game_engine.select_random_event("food", "quality_inspection", rng=LastCandidate())
    assert selected in EVENTS
    assert selected != "quality_inspection"

    sampled = {
        game_engine.select_random_event("food", rng=random.Random(seed))
        for seed in range(100)
    }
    assert sampled == set(EVENTS)


def test_active_contract_keeps_random_event_after_reload(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    state = make_state(repo.get_offers()[0])
    selected_event = state["offer"]["event_id"]
    assert selected_event in EVENTS
    repo.create_active_contract(state)
    assert repo.load_active_contract()["offer"]["event_id"] == selected_event


def test_rank_unlocks_six_buyers_per_tier(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    assert len(repo.get_offers()) == 6
    assert len(repo.get_locked_offers()) == 12

    with repo._connect() as conn:
        conn.execute("UPDATE company SET rank_level = 2 WHERE id = 1")
    assert len(repo.get_offers()) == 12
    assert len(repo.get_locked_offers()) == 6

    with repo._connect() as conn:
        conn.execute("UPDATE company SET rank_level = 3 WHERE id = 1")
    assert len(repo.get_offers()) == 18
    assert repo.get_locked_offers() == []



def test_rank_update_after_six_starter_trades_checks_all_business_metrics(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    starter_offers = list(repo.get_offers())
    assert len(starter_offers) == 6
    for offer in starter_offers[:6]:
        settle_offer(offer)
    company = repo.get_company()
    summary = repo.get_growth_summary()
    expected = growth.next_rank_level(1, summary["settled"], company["reputation"], summary["profit"])
    assert company["rank_level"] == expected
    assert len(repo.get_offers()) == (12 if expected >= 2 else 6)
    assert len(repo.get_locked_offers()) == (6 if expected >= 2 else 12)


def test_recovery_offer_unblocks_buyer_below_next_reorder_threshold(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    first = OPPORTUNITIES[0]
    with repo._connect() as conn:
        conn.execute(
            """UPDATE buyer_relationships
               SET relationship_score = 50, settled_deals = 2, repeat_deals_completed = 1, cycle_reorders_completed = 1
               WHERE buyer_id = ?""",
            (first["id"],),
        )

    recovery = next(item for item in repo.get_offers() if item["source_offer_id"] == first["id"])
    assert recovery["is_recovery"] is True
    assert recovery["next_repeat_number"] == 2
    assert recovery["quantity"] == max(1, round(first["quantity"] * 0.60))
    assert recovery["target_unit_price"] == round(first["target_unit_price"] * 0.97)

    state, change = settle_offer(recovery)
    assert change["score_after"] >= 50
    with repo._connect() as conn:
        row = conn.execute(
            "SELECT settled_deals, repeat_deals_completed FROM buyer_relationships WHERE buyer_id = ?",
            (first["id"],),
        ).fetchone()
    assert row["settled_deals"] == 3
    assert row["repeat_deals_completed"] == 1
    next_offer = next(item for item in repo.get_offers() if item["source_offer_id"] == first["id"])
    assert next_offer["id"] == f"{first['id']}_R2"
    assert not next_offer.get("is_recovery")



def test_first_time_buyer_with_damaged_relationship_gets_recovery_offer(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    first = OPPORTUNITIES[0]
    with repo._connect() as conn:
        conn.execute("UPDATE buyer_relationships SET relationship_score = 35 WHERE buyer_id = ?", (first["id"],))
    recovery = next(item for item in repo.get_offers() if item["source_offer_id"] == first["id"])
    assert recovery["is_recovery"] is True
    assert recovery["next_repeat_number"] == 1


def test_monthly_fixed_costs_include_office_and_staff():
    costs = game_engine.monthly_fixed_costs({"sales_level": 2, "logistics_level": 1})
    assert costs == {
        "office_rent": 450_000,
        "office_operations": 250_000,
        "sales_salary": 200_000,
        "logistics_salary": 120_000,
        "total": 1_020_000,
    }


def test_monthly_cost_is_charged_once_and_month_advances_once(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    with repo._connect() as conn:
        conn.execute("UPDATE company SET sales_level = 1, logistics_level = 1 WHERE id = 1")
    state = make_state(repo.get_offers()[0])
    assert repo.create_active_contract(state)
    result = best_result(state)
    before = repo.get_company()

    first_change = repo.settle_contract(state, result)
    after = repo.get_company()
    stored = repo.get_history(1)[0]["state"]["result"]
    assert stored["monthly_expenses"] == 920_000
    assert after["cash"] == (
        before["cash"] + stored["profit"] + stored["bonus_reward_cash"] - 920_000
    )
    assert after["current_month"] == before["current_month"] + 1
    assert repo.settle_contract(state, result) is None
    assert repo.get_company()["cash"] == after["cash"]
    assert repo.get_company()["current_month"] == after["current_month"]
    assert len([entry for entry in repo.get_ledger() if entry["entry_type"] == "monthly_expense"]) == 1


def test_rejected_quote_penalizes_reputation_and_relationship_only_once(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    state = make_state(repo.get_offers()[0])
    before_company = repo.get_company()["reputation"]
    before_buyer = repo.get_relationship(state["offer"])["relationship_score"]

    first = repo.record_lost_quote(state)
    second = repo.record_lost_quote(state)
    assert first == second
    assert first["company_reputation_after"] == before_company - 1
    assert first["buyer_relationship_after"] == before_buyer - 2
    assert repo.get_company()["reputation"] == before_company - 1
    assert repo.get_relationship(state["offer"])["relationship_score"] == before_buyer - 2


def test_buyer_counteroffer_requires_relationship_and_moderately_high_quote():
    assert game_engine.buyer_counteroffer(100_000, 110_000, 65)["unit_price"] < 100_000
    assert game_engine.buyer_counteroffer(100_000, 110_000, 39) is None
    assert game_engine.buyer_counteroffer(100_000, 120_000, 80) is None
    assert game_engine.buyer_counteroffer(100_000, 90_000, 80) is None


def test_monthly_trend_rotates_deterministically():
    first = game_engine.monthly_market_trend(1)
    assert first == game_engine.monthly_market_trend(1)
    assert first != game_engine.monthly_market_trend(2)
    assert game_engine.monthly_market_trend(1) == game_engine.monthly_market_trend(1 + len(MARKET_TRENDS))
    assert game_engine.market_trend_modifier(first, "food") == 4


def test_product_mastery_grows_and_affects_proposal_probability(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    assert repo.get_product_mastery_level("food") == 1
    state, _ = settle_offer(repo.get_offers()[0])
    assert repo.get_product_mastery_level("food") == 1
    # Three A/S grade trades accumulate enough experience for level 2.
    for _ in range(2):
        offer = repo.get_offers()[0]
        settle_offer(offer)
    assert repo.get_product_mastery_level("food") >= 2
    base = game_engine.quote_probability(100_000, 100_000)
    mastered = game_engine.quote_probability(
        100_000, 100_000, mastery_bonus=game_engine.mastery_probability_bonus(2)
    )
    assert mastered > base


def test_company_policy_can_change_once_each_month(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    ok, _ = repo.set_company_policy("customer_first")
    assert ok is True
    assert repo.get_company()["company_policy"] == "customer_first"
    ok, _ = repo.set_company_policy("cost_saving")
    assert ok is False

    state = make_state(repo.get_offers()[0], company_policy="customer_first")
    assert repo.create_active_contract(state)
    repo.settle_contract(state, best_result(state))
    ok, _ = repo.set_company_policy("cost_saving")
    assert ok is True
    assert repo.get_company()["company_policy"] == "cost_saving"


def test_bonus_objectives_are_evaluated():
    on_time = next(item for item in BONUS_OBJECTIVES if item["condition"] == "on_time")
    passed = game_engine.evaluate_bonus_objective(on_time, {"days_late": 0})
    failed = game_engine.evaluate_bonus_objective(on_time, {"days_late": 1})
    assert passed["completed"] is True and passed["reward_cash"] > 0
    assert failed["completed"] is False and failed["reward_cash"] == 0


def test_customer_bonus_objective_uses_reachable_score_and_keeps_legacy_contract_rule():
    objective = next(item for item in BONUS_OBJECTIVES if item["id"] == "customer_goal")
    assert objective["condition"] == "customer_17"
    assert game_engine.evaluate_bonus_objective(objective, {"customer_score": 17})["completed"] is True
    assert game_engine.evaluate_bonus_objective(objective, {"customer_score": 16})["completed"] is False
    # 이미 진행 중인 구버전 계약은 기존 18점 기준을 유지한다.
    legacy = {**objective, "condition": "customer_18"}
    assert game_engine.evaluate_bonus_objective(legacy, {"customer_score": 17})["completed"] is False
    assert game_engine.evaluate_bonus_objective(legacy, {"customer_score": 18})["completed"] is True


def test_every_bonus_objective_is_achievable_in_every_event():
    base_offer = OPPORTUNITIES[0]
    for event_id in EVENTS:
        offer = {**base_offer, "event_id": event_id}
        for objective in BONUS_OBJECTIVES:
            can_complete = False
            for choice_code in EVENTS[event_id]["choices"]:
                for supplier_code in game_engine.SUPPLIERS:
                    for shipping_code in game_engine.SHIPPING:
                        result = game_engine.evaluate_contract(
                            offer, int(offer["target_unit_price"]), supplier_code,
                            shipping_code, choice_code, company_policy="balanced",
                        )
                        if game_engine.evaluate_bonus_objective(objective, result)["completed"]:
                            can_complete = True
                            break
                    if can_complete:
                        break
                if can_complete:
                    break
            assert can_complete, f"{objective['id']} cannot be completed during {event_id}"



def test_event_choices_apply_shipping_speed_and_quality_effects():
    offer = OPPORTUNITIES[0]
    event_offer = {**offer, "event_id": "deadline_advance"}
    ordinary = game_engine.evaluate_contract(event_offer, offer["target_unit_price"], "balanced", "economy", "keep_schedule")
    rush = game_engine.evaluate_contract(event_offer, offer["target_unit_price"], "balanced", "economy", "rush")
    assert rush["total_days"] < ordinary["total_days"]

    quality_offer = {**offer, "event_id": "quality_inspection"}
    recheck = game_engine.evaluate_contract(quality_offer, offer["target_unit_price"], "balanced", "economy", "recheck")
    discount = game_engine.evaluate_contract(quality_offer, offer["target_unit_price"], "balanced", "economy", "discount")
    assert recheck["quality_score"] > discount["quality_score"]


def test_policy_changes_contract_cost_and_quality_tradeoff():
    offer = {**OPPORTUNITIES[0], "event_id": "port_congestion"}
    choice = next(iter(EVENTS["port_congestion"]["choices"]))
    balanced = game_engine.evaluate_contract(offer, offer["target_unit_price"], "balanced", "economy", choice)
    cost_saving = game_engine.evaluate_contract(
        offer, offer["target_unit_price"], "balanced", "economy", choice, company_policy="cost_saving"
    )
    assert cost_saving["supplier_cost"] < balanced["supplier_cost"]
    assert cost_saving["quality_score"] < balanced["quality_score"]


def test_company_rank_rules_are_monotonic():
    assert growth.next_rank_level(1, 12, 52, 1_500_000) == 2
    assert growth.next_rank_level(2, 54, 65, 16_000_000) == 3
    assert growth.next_rank_level(3, 150, 88, 95_000_000) == 4
    assert growth.next_rank_level(1, 11, 100, 100_000_000) == 1
    assert growth.next_rank_level(2, 54, 64, 100_000_000) == 2
    assert growth.next_rank_level(3, 1, 20, -1_000_000) == 3


def test_reorder_offers_include_canonical_buyer_id_for_all_ui_pages(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    initial_offers = repo.get_offers()
    assert all(item["buyer_id"] == item["id"] for item in initial_offers)

    # A settled first trade unlocks a repeat offer for the same buyer.
    settle_offer(initial_offers[0])
    offers = repo.get_offers()
    repeat = next(item for item in offers if item.get("repeat_number", 0) == 1)

    assert repeat["id"].endswith("_R1")
    assert repeat["buyer_id"] == repeat["source_offer_id"]
    assert repeat["buyer_id"] == initial_offers[0]["id"]

    # Every currently available offer must be safe for buyer-keyed UI lookups.
    assert all(item.get("buyer_id") for item in offers)
    assert len({item["buyer_id"] for item in offers}) == len(offers)



def test_competitor_price_cut_reduces_unit_price_and_revenue_explicitly():
    offer = {**OPPORTUNITIES[0], "event_id": "price_competition"}
    quote = 100_000

    cut = game_engine.evaluate_contract(offer, quote, "balanced", "economy", "match_price")
    keep = game_engine.evaluate_contract(offer, quote, "balanced", "economy", "keep_price")

    assert cut["unit_price_before_event"] == quote
    assert cut["unit_price_after_event"] == 97_000
    assert cut["unit_price_adjustment_per_unit"] == -3_000
    assert cut["unit_price_adjustment_total"] == -3_000 * offer["quantity"]
    assert cut["revenue_before_event"] == quote * offer["quantity"]
    assert cut["revenue"] == 97_000 * offer["quantity"]
    assert cut["revenue"] < keep["revenue"]
    assert cut["event_cost"] == 0  # A selling-price cut lowers revenue; it is not an extra expense.
    assert cut["profit"] == cut["revenue"] - cut["total_cost"]


def test_competitor_quality_response_charges_the_advertised_extra_cost():
    offer = {**OPPORTUNITIES[0], "event_id": "price_competition"}
    result = game_engine.evaluate_contract(offer, 100_000, "balanced", "economy", "show_quality")
    baseline = game_engine.evaluate_contract(offer, 100_000, "balanced", "economy", "keep_price")

    assert result["event_cost"] == 70_000
    assert result["unit_price_after_event"] == 100_000
    assert result["revenue"] == baseline["revenue"]
    assert result["profit"] == baseline["profit"] - 70_000


def test_supplier_and_shipping_ui_cost_helpers_match_settlement_rules():
    offer = OPPORTUNITIES[0]
    normal = game_engine.calculate_supplier_cost(offer, "balanced", "balanced", 1)
    cost_saving = game_engine.calculate_supplier_cost(offer, "balanced", "cost_saving", 1)
    mastered = game_engine.calculate_supplier_cost(offer, "balanced", "balanced", 3)
    quality = game_engine.calculate_supplier_cost(offer, "balanced", "quality_first", 1)

    assert cost_saving < normal
    assert mastered < normal
    assert quality > normal
    assert game_engine.calculate_shipping_cost("economy", "delivery_first") > game_engine.calculate_shipping_cost("economy", "balanced")


def test_all_event_choices_produce_consistent_financial_totals():
    for event_id, event in EVENTS.items():
        offer = {**OPPORTUNITIES[0], "event_id": event_id}
        for choice_id in event["choices"]:
            result = game_engine.evaluate_contract(
                offer, 100_000, "balanced", "economy", choice_id,
            )
            assert result["profit"] == result["revenue"] - result["total_cost"], (event_id, choice_id)
            assert result["total_cost"] == (
                result["supplier_cost"] + result["shipping_cost"] + result["event_cost"]
            ), (event_id, choice_id)


def test_reputation_gain_is_reduced_but_penalties_are_unchanged():
    assert growth.scale_reputation_delta(5) == 1
    assert growth.scale_reputation_delta(2) == 0
    assert growth.scale_reputation_delta(1) == 0
    assert growth.scale_reputation_delta(-3) == -3


def test_supplier_cost_includes_global_ten_percent_difficulty_increase():
    offer = OPPORTUNITIES[0]
    normal = game_engine.calculate_supplier_cost(offer, "balanced")
    expected = round(offer["base_unit_cost"] * offer["quantity"] * 1.10)
    assert normal == expected


def test_long_term_balance_rewards_and_base_monthly_costs():
    assert [item["reward_cash"] for item in BONUS_OBJECTIVES] == [60_000, 80_000, 70_000, 60_000]
    assert game_engine.monthly_fixed_costs({"sales_level": 0, "logistics_level": 0})["total"] == 700_000
