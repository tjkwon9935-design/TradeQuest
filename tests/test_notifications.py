from database import repository as repo
from core.game_data import OPPORTUNITIES
from core.game_engine import build_contract_state


def use_temp(monkeypatch, tmp_path):
    monkeypatch.setattr(repo, "DATA_DIR", tmp_path)
    monkeypatch.setattr(repo, "DB_PATH", tmp_path / "notifications.db")
    repo.init_db()


def test_quote_rejection_reduces_company_and_buyer_trust_once(monkeypatch, tmp_path):
    use_temp(monkeypatch, tmp_path)
    offer = OPPORTUNITIES[0]
    state = build_contract_state(offer, offer["target_unit_price"] + 1000,
                                 {"probability": 40.0, "roll": 95, "won": False})

    effects = repo.record_lost_quote(state)
    company = repo.get_company()
    buyer = next(row for row in repo.get_relationships() if row["buyer_id"] == offer["id"])

    assert company["reputation"] == 49
    assert buyer["relationship_score"] == 48
    assert effects["company_reputation_delta"] == -1
    assert effects["buyer_relationship_delta"] == -2
    assert repo.get_history(1)[0]["status"] == "lost"

    # 같은 contract_id를 다시 전달해도 감점은 한 번만 적용한다.
    repo.record_lost_quote(state)
    assert repo.get_company()["reputation"] == 49
    assert next(row for row in repo.get_relationships() if row["buyer_id"] == offer["id"])["relationship_score"] == 48


def test_notification_center_persists_events_and_read_state(monkeypatch, tmp_path):
    use_temp(monkeypatch, tmp_path)
    welcome = repo.get_notifications()
    assert len(welcome) == 1
    assert repo.get_unread_notification_count() == 1

    repo.add_notification("unit:test:event", "system", "테스트 알림", "알림 중복 저장을 확인합니다.", "알림")
    repo.add_notification("unit:test:event", "system", "테스트 알림", "알림 중복 저장을 확인합니다.", "알림")
    assert sum(row["event_key"] == "unit:test:event" for row in repo.get_notifications()) == 1

    repo.mark_all_notifications_read()
    assert repo.get_unread_notification_count() == 0
    repo.add_notification("unit:test:second", "buyer", "거래처 알림", "관계도가 변경되었습니다.", "거래처 보기")
    unread = [row for row in repo.get_notifications() if not row["is_read"]]
    assert len(unread) == 1
    repo.mark_notification_read(unread[0]["id"])
    assert repo.get_unread_notification_count() == 0


def test_successful_contract_creates_persistent_notification(monkeypatch, tmp_path):
    use_temp(monkeypatch, tmp_path)
    offer = OPPORTUNITIES[0]
    state = build_contract_state(offer, offer["target_unit_price"],
                                 {"probability": 72.0, "roll": 10, "won": True})
    assert repo.create_active_contract(state)
    notifications = repo.get_notifications()
    assert any(item["title"] == "거래 제안이 수락되었습니다" for item in notifications)
