from collections import Counter

from core.game_data import EVENTS, OPPORTUNITIES
from core import game_engine, growth
from database import repository as repo


def use_temp_db(monkeypatch, tmp_path):
    monkeypatch.setattr(repo, "DATA_DIR", tmp_path)
    monkeypatch.setattr(repo, "DB_PATH", tmp_path / "recontract_test.db")
    repo.init_db()


def finish_offer(offer):
    state = game_engine.build_contract_state(
        offer,
        int(offer["target_unit_price"]),
        {"probability": 72.0, "roll": 1, "won": True},
        previous_event_id=repo.get_last_event_id(),
        company_policy="balanced",
        mastery_level=repo.get_product_mastery_level(offer.get("product_group", "food")),
    )
    assert repo.create_active_contract(state)
    event = EVENTS[state["offer"]["event_id"]]
    candidates = [
        game_engine.evaluate_contract(
            state["offer"], state["quote_unit_price"], "premium", "express", choice_code
        )
        for choice_code in event["choices"]
    ]
    result = max(candidates, key=lambda item: item["total_score"])
    change = repo.settle_contract(state, result)
    assert change is not None
    return state, change


def get_buyer_offer(buyer_id):
    return next((offer for offer in repo.get_offers() if offer["buyer_id"] == buyer_id), None)


def test_all_18_buyers_have_unique_products_and_preserve_product_group_distribution():
    assert len(OPPORTUNITIES) == 18
    products = [offer["product"] for offer in OPPORTUNITIES]
    assert len(set(products)) == 18
    assert Counter(offer["product_group"] for offer in OPPORTUNITIES) == {
        "food": 6, "beauty": 3, "components": 4, "lifestyle": 5
    }


def test_completed_reorder_cycle_waits_two_months_then_offers_recontract(monkeypatch, tmp_path):
    use_temp_db(monkeypatch, tmp_path)
    buyer_id = OPPORTUNITIES[0]["id"]

    # 최초 거래 + 현재 사이클의 재주문 3회를 실제 DB에 정산한다.
    initial = get_buyer_offer(buyer_id)
    assert initial and initial["offer_type"] == "new"
    finish_offer(initial)

    for repeat_number in (1, 2, 3):
        with repo._connect() as conn:
            conn.execute("UPDATE buyer_relationships SET relationship_score = 90 WHERE buyer_id = ?", (buyer_id,))
        offer = get_buyer_offer(buyer_id)
        assert offer is not None
        assert offer["repeat_number"] == repeat_number
        finish_offer(offer)

    relationship = next(item for item in repo.get_relationships() if item["buyer_id"] == buyer_id)
    assert relationship["cycle_reorders_completed"] == 3
    assert relationship["repeat_deals_completed"] == 3
    ready_month = relationship["next_recontract_month"]
    assert ready_month == repo.get_company()["current_month"] + growth.RECONTRACT_COOLDOWN_MONTHS
    assert get_buyer_offer(buyer_id) is None

    # 2개월 휴지기 전에는 제안이 없고, 도달한 달에는 재계약 제안이 생긴다.
    with repo._connect() as conn:
        conn.execute("UPDATE company SET current_month = ? WHERE id = 1", (ready_month - 1,))
        conn.execute("UPDATE buyer_relationships SET relationship_score = 85 WHERE buyer_id = ?", (buyer_id,))
    assert get_buyer_offer(buyer_id) is None
    with repo._connect() as conn:
        conn.execute("UPDATE company SET current_month = ? WHERE id = 1", (ready_month,))
    recontract = get_buyer_offer(buyer_id)
    assert recontract is not None
    assert recontract["is_recontract"] is True
    assert recontract["recontract_number"] == 1
    assert recontract["id"].endswith("_RC1")
    assert 90 <= round(recontract["quantity"] * 100 / OPPORTUNITIES[0]["quantity"]) <= 110
    assert 97 <= round(recontract["target_unit_price"] * 100 / OPPORTUNITIES[0]["target_unit_price"]) <= 103
    assert get_buyer_offer(buyer_id) == recontract  # rerun에도 제안 조건이 고정된다.

    finish_offer(recontract)
    next_offer = get_buyer_offer(buyer_id)
    assert next_offer is not None
    assert next_offer["repeat_number"] == 1
    assert next_offer["recontract_count"] == 1
    assert next_offer["id"].endswith("_RC1_R1")

    # 첫 재계약 사이클도 재주문 3회 후 다시 휴지기를 거쳐 2차 재계약으로 이어진다.
    for repeat_number in (1, 2, 3):
        with repo._connect() as conn:
            conn.execute("UPDATE buyer_relationships SET relationship_score = 90 WHERE buyer_id = ?", (buyer_id,))
        offer = get_buyer_offer(buyer_id)
        assert offer and offer["repeat_number"] == repeat_number
        finish_offer(offer)
    relationship = next(item for item in repo.get_relationships() if item["buyer_id"] == buyer_id)
    with repo._connect() as conn:
        conn.execute("UPDATE company SET current_month = ? WHERE id = 1", (relationship["next_recontract_month"],))
        conn.execute("UPDATE buyer_relationships SET relationship_score = 85 WHERE buyer_id = ?", (buyer_id,))
    second_recontract = get_buyer_offer(buyer_id)
    assert second_recontract and second_recontract["is_recontract"] is True
    assert second_recontract["recontract_number"] == 2
    assert second_recontract["id"].endswith("_RC2")


def test_low_relationship_after_cooldown_gets_recontract_recovery_offer(monkeypatch, tmp_path):
    use_temp_db(monkeypatch, tmp_path)
    buyer_id = OPPORTUNITIES[0]["id"]
    finish_offer(get_buyer_offer(buyer_id))
    for repeat_number in (1, 2, 3):
        with repo._connect() as conn:
            conn.execute("UPDATE buyer_relationships SET relationship_score = 90 WHERE buyer_id = ?", (buyer_id,))
        offer = get_buyer_offer(buyer_id)
        assert offer and offer["repeat_number"] == repeat_number
        finish_offer(offer)

    relationship = next(item for item in repo.get_relationships() if item["buyer_id"] == buyer_id)
    with repo._connect() as conn:
        conn.execute("UPDATE company SET current_month = ? WHERE id = 1", (relationship["next_recontract_month"],))
        conn.execute("UPDATE buyer_relationships SET relationship_score = 48 WHERE buyer_id = ?", (buyer_id,))

    recovery = get_buyer_offer(buyer_id)
    assert recovery is not None
    assert recovery["is_recovery"] is True
    assert recovery["is_recontract_recovery"] is True
    assert recovery["next_repeat_number"] == 0

    finish_offer(recovery)
    refreshed = next(item for item in repo.get_relationships() if item["buyer_id"] == buyer_id)
    assert refreshed["cycle_reorders_completed"] == 3
    assert refreshed["recontract_count"] == 0
    # 회복 거래는 재주문 회차를 소비하지 않으며, 관계도 회복 후 재계약으로 이어진다.
    with repo._connect() as conn:
        conn.execute("UPDATE buyer_relationships SET relationship_score = 70 WHERE buyer_id = ?", (buyer_id,))
    recontract = get_buyer_offer(buyer_id)
    assert recontract and recontract["is_recontract"] is True


def test_recontract_offer_builder_is_deterministic_and_cycles_have_unique_ids():
    template = OPPORTUNITIES[0]
    first = growth.build_recontract_offer(template, 1, 80)
    assert first == growth.build_recontract_offer(template, 1, 80)
    second = growth.build_recontract_offer(template, 2, 80)
    assert first["id"] != second["id"]
    assert first["quantity"] != template["quantity"] or first["target_unit_price"] != template["target_unit_price"]
    assert 0.90 <= first["quantity"] / template["quantity"] <= 1.10
    assert 0.97 <= first["target_unit_price"] / template["target_unit_price"] <= 1.03
    assert growth.build_recontract_offer(template, 1, 59) is None


def test_legacy_completed_reorder_cycle_migrates_without_losing_relationship(monkeypatch, tmp_path):
    use_temp_db(monkeypatch, tmp_path)
    buyer_id = OPPORTUNITIES[0]["id"]
    with repo._connect() as conn:
        conn.execute("UPDATE buyer_relationships SET settled_deals = 4, repeat_deals_completed = 3, relationship_score = 82 WHERE buyer_id = ?", (buyer_id,))
        conn.execute("DELETE FROM schema_migrations WHERE version = 4")
        conn.execute("UPDATE company SET current_month = 15 WHERE id = 1")
    repo.init_db()
    relationship = next(item for item in repo.get_relationships() if item["buyer_id"] == buyer_id)
    assert relationship["settled_deals"] == 4
    assert relationship["repeat_deals_completed"] == 3
    assert relationship["cycle_reorders_completed"] == 3
    assert relationship["next_recontract_month"] == 15
    assert get_buyer_offer(buyer_id)["is_recontract"] is True
