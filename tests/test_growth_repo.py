from core.game_data import EVENTS
from core.game_engine import build_contract_state, evaluate_contract
from database import repository as repo


def use_temp(monkeypatch, tmp_path):
    monkeypatch.setattr(repo, "DATA_DIR", tmp_path)
    monkeypatch.setattr(repo, "DB_PATH", tmp_path / "g.db")
    repo.init_db()


def start(offer):
    return build_contract_state(offer, offer["target_unit_price"], {"probability": 72.0, "roll": 1, "won": True})


def finish(state):
    event = EVENTS[state["offer"]["event_id"]]
    # 각 무작위 이벤트에서 유효한 대응 중 가장 좋은 결과를 골라 관계 회복/재주문 흐름을 검증한다.
    results = [
        evaluate_contract(state["offer"], state["quote_unit_price"], "premium", "express", choice_code)
        for choice_code in event["choices"]
    ]
    result = max(results, key=lambda item: item["total_score"])
    return repo.settle_contract(state, result)


def test_settle_once_then_reorder(monkeypatch, tmp_path):
    use_temp(monkeypatch, tmp_path)
    state = start(repo.get_offers()[0])
    assert repo.create_active_contract(state)
    assert not repo.create_active_contract(start(repo.get_offers()[1]))
    assert repo.get_relationships()[0]["relationship_score"] == 50
    assert finish(state)["reorder_unlocked"] == 1
    cash = repo.get_company()["cash"]
    assert finish(state) is None
    assert repo.get_company()["cash"] == cash
    scores = [r["relationship_score"] for r in repo.get_relationships()]
    assert scores[0] > 50 and set(scores[1:]) == {50}
    assert repo.get_offers()[0]["id"] == "JP_YUZU_01_R1"
    repo.record_lost_quote(start(repo.get_offers()[0]))
    repo.init_db()
    assert repo.get_offers()[0]["repeat_number"] == 1


def test_migration_keeps_data_and_runs_once(monkeypatch, tmp_path):
    use_temp(monkeypatch, tmp_path)
    state = start(repo.get_offers()[0])
    repo.create_active_contract(state)
    finish(state)
    before = (repo.get_company(), repo.get_relationships()[0]["relationship_score"], repo.get_ledger())
    with repo._connect() as conn:  # 기능 적용 전 DB로 되돌린다
        conn.execute("DROP TABLE buyer_relationships")
        conn.execute("DROP TABLE schema_migrations")
        conn.execute("ALTER TABLE company DROP COLUMN rank_level")
    repo.init_db()
    repo.init_db()
    after = (repo.get_company(), repo.get_relationships()[0]["relationship_score"], repo.get_ledger())
    assert before == after
    assert len(repo.get_relationships()) == 18
    assert list((tmp_path / "backups").glob("save_pre_migration_*.db"))
