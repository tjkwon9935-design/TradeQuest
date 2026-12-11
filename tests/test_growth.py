import pytest

from core import growth as g

BASE = {"id": "JP_YUZU_01", "quantity": 100, "target_unit_price": 10000}


@pytest.mark.parametrize("level", [2, 3, 4])
def test_rank_boundaries(level):
    goals = g.RANK_RULES[level]
    assert g.next_rank_level(1, *goals) == level
    for i in range(3):
        short = list(goals)
        short[i] -= 1
        assert g.next_rank_level(1, *short) < level


def test_rank_is_kept_and_progress():
    assert g.next_rank_level(3, 0, 0, -1) == 3
    assert g.rank_progress(1, 0, 50, -5)["profit"][2] == 0
    assert g.rank_progress(4, 99, 99, 99) is None


@pytest.mark.parametrize("grade,expected", [("S", 54), ("A", 53), ("B", 52), ("C", 45)])
def test_relationship(grade, expected):
    assert g.relationship_after(50, grade, False) == expected
    assert g.relationship_after(50, grade, True) == expected - 4


def test_relationship_limits_and_labels():
    assert g.relationship_after(99, "S", False) == 100
    assert g.relationship_after(1, "C", True) == 0
    scores = (39, 40, 55, 65, 80)
    assert [g.relationship_label(s) for s in scores] == [
        "관계 악화", "거래 시작", "신뢰 형성", "우수 거래처", "핵심 파트너"]


@pytest.mark.parametrize("n,need,qty,price", [(1, 48, 105, 10000), (2, 60, 110, 9900), (3, 75, 115, 9800)])
def test_reorder(n, need, qty, price):
    offer = g.build_reorder(BASE, n, need)
    assert (offer["id"], offer["quantity"], offer["target_unit_price"]) == (f"JP_YUZU_01_R{n}", qty, price)
    assert g.build_reorder(BASE, n, need - 1) is None
    assert BASE["quantity"] == 100


def test_no_reorder_before_first_or_after_third():
    assert g.build_reorder(BASE, 0, 100) is None
    assert g.build_reorder(BASE, 4, 100) is None


def test_relationship_display_status_never_exposes_boolean_flags():
    unlocked = {"unlocked": True, "relationship_score": 70, "settled_deals": 1}
    locked = {"unlocked": False, "required_rank": 3, "relationship_score": 50}
    assert g.relationship_display_status(unlocked) == "우수 거래처"
    assert g.relationship_display_status(unlocked, {"is_recovery": True}) == "관계 회복 거래 가능"
    assert g.relationship_display_status(unlocked, {"repeat_number": 2}) == "2차 재주문 가능"
    assert g.relationship_display_status(locked) == "회사 Lv.3에서 해금"
    assert all(isinstance(g.relationship_display_status(item), str) for item in (unlocked, locked))
    assert "True" not in g.relationship_display_status(unlocked)
    assert "False" not in g.relationship_display_status(locked)
