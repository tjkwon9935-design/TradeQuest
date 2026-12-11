import json

from core.game_data import EVENTS, OPPORTUNITIES
from core.game_engine import build_contract_state, evaluate_contract
from database import repository as repo


def configure_temp_db(monkeypatch, tmp_path):
    monkeypatch.setattr(repo, "DATA_DIR", tmp_path)
    monkeypatch.setattr(repo, "DB_PATH", tmp_path / "test_tradequest.db")
    repo.init_db()


def make_state():
    offer = OPPORTUNITIES[0]
    return build_contract_state(offer, offer["target_unit_price"], {"probability": 72.0, "roll": 24, "won": True})


def test_company_is_created_with_starter_balance(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    company = repo.get_company()
    assert company["cash"] == 15_000_000
    assert company["reputation"] == 50


def test_active_contract_survives_reload(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    state = make_state()
    repo.create_active_contract(state)
    loaded = repo.load_active_contract()
    assert loaded["contract_id"] == state["contract_id"]
    loaded["supplier_code"] = "balanced"
    loaded["step"] = "shipping"
    repo.save_active_contract(loaded)
    reloaded = repo.load_active_contract()
    assert reloaded["supplier_code"] == "balanced"
    assert reloaded["step"] == "shipping"


def test_settlement_updates_company_and_history_atomically(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    state = make_state()
    repo.create_active_contract(state)
    event = EVENTS[state["offer"]["event_id"]]
    result = max(
        [evaluate_contract(state["offer"], 43_200, "balanced", "economy", choice)
         for choice in event["choices"]],
        key=lambda item: item["total_score"],
    )
    initial = repo.get_company()
    repo.settle_contract(state, result)
    updated = repo.get_company()
    latest = repo.get_history(1)[0]
    stored_result = latest["state"]["result"]
    assert updated["cash"] == (
        initial["cash"] + stored_result["profit"] + stored_result["bonus_reward_cash"]
        - stored_result["monthly_expenses"]
    )
    assert updated["current_month"] == 2
    assert updated["completed_deals"] == 1
    assert repo.load_active_contract() is None
    assert latest["status"] == "settled"
    assert stored_result["total_score"] == result["total_score"]
    assert latest["state"]["offer"]["quantity"] == OPPORTUNITIES[0]["quantity"]


def test_upgrade_deducts_cash_and_increases_level(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    success, _ = repo.purchase_upgrade("sales")
    company = repo.get_company()
    assert success is True
    assert company["sales_level"] == 1
    assert company["cash"] == 11_000_000


def test_settlement_scales_positive_reputation_gain(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    state = make_state()
    state["bonus_objective"] = None
    assert repo.create_active_contract(state)
    result = evaluate_contract(
        {**state["offer"], "event_id": state["offer"]["event_id"]},
        state["quote_unit_price"], "balanced", "economy",
        next(iter(EVENTS[state["offer"]["event_id"]]["choices"])),
    )
    result["reputation_delta"] = 5
    repo.settle_contract(state, result)
    stored = repo.get_history(1)[0]["state"]["result"]
    assert stored["reputation_delta_before_balance"] == 5
    assert stored["reputation_delta"] == 1
    assert repo.get_company()["reputation"] == 51


def test_settlement_returns_bonus_and_monthly_results_for_immediate_result_screen(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    state = make_state()
    state["offer"]["event_id"] = "port_congestion"
    state["event_id"] = "port_congestion"
    state["bonus_objective"] = {
        "id": "on_time", "title": "정시 납품", "condition": "on_time",
        "reward_cash": 70_000, "reward_reputation": 1,
    }
    state["supplier_code"] = "premium"
    state["shipping_code"] = "express"
    result = evaluate_contract(
        state["offer"], state["quote_unit_price"], "premium", "express", "priority"
    )
    assert result["days_late"] == 0
    assert repo.create_active_contract(state)

    change = repo.settle_contract(state, result)
    assert change["bonus_objective_completed"] is True
    assert change["bonus_reward_cash"] == 70_000
    assert change["bonus_reward_reputation"] == 1
    assert change["monthly_expenses"] > 0
    assert "monthly_expense_breakdown" in change
    assert "cash_after_settlement" in change

    latest = repo.get_history(1)[0]["state"]["result"]
    assert latest["bonus_objective_completed"] is True
    assert latest["bonus_reward_cash"] == change["bonus_reward_cash"]


def test_relationship_results_include_display_labels_not_boolean_text(monkeypatch, tmp_path):
    configure_temp_db(monkeypatch, tmp_path)
    relationships = repo.get_relationships()
    assert len(relationships) == len(OPPORTUNITIES)
    for buyer in relationships:
        assert isinstance(buyer["unlocked"], bool)
        assert isinstance(buyer["unlock_status_label"], str)
        assert isinstance(buyer["relationship_status_label"], str)
        assert buyer["unlock_status_label"] in ("해금", f"회사 Lv.{buyer['required_rank']}에서 해금")
        assert buyer["relationship_status_label"] in {
            "핵심 파트너", "우수 거래처", "신뢰 형성", "거래 시작", "관계 악화"
        }
