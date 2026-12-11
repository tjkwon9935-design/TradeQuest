"""회사 등급, 거래처 관계도, 재주문 규칙. Streamlit/SQLite에 의존하지 않는 순수 함수."""

from copy import deepcopy
from zlib import crc32

RANK_NAMES = {1: "신생 무역회사", 2: "성장 무역회사", 3: "유망 종합상사", 4: "글로벌 무역기업"}
# 레벨: (누적 정산 거래 수, 회사 평판, 누적 순이익 하한).
# 20시간 목표: 균형형 운영의 완주 중앙값은 약 150~160건. 거래당 8분을
# 설계 가정으로 사용하며, 실제 플레이 시간은 플레이 방식에 따라 달라진다.
RANK_RULES = {
    2: (12, 52, 1_500_000),
    3: (54, 65, 16_000_000),
    4: (150, 88, 95_000_000),
}
INITIAL_RELATIONSHIP = 50
GRADE_DELTA = {"S": 4, "A": 3, "B": 2, "C": -5}
LATE_PENALTY = 4
REPUTATION_GAIN_MULTIPLIER = 0.20
LOST_QUOTE_REPUTATION_PENALTY = 1
LOST_QUOTE_RELATIONSHIP_PENALTY = 2
REORDER_MIN_SCORE = {1: 48, 2: 60, 3: 75}
REORDER_PERCENT = {1: (105, 100), 2: (110, 99), 3: (115, 98)}  # (수량 %, 단가 %)
REORDERS_PER_CYCLE = 3
RECONTRACT_COOLDOWN_MONTHS = 2
RECONTRACT_MIN_SCORE = 65


def next_rank_level(current, settled, reputation, profit):
    """달성한 최고 등급. 한 번 오른 등급은 내려가지 않는다."""
    reached = [level for level, (d, r, p) in RANK_RULES.items()
               if settled >= d and reputation >= r and profit >= p]
    return max([current, *reached])


def rank_progress(current, settled, reputation, profit):
    """다음 등급의 조건별 (현재값, 목표값, 진행률). 최고 등급이면 None."""
    if current >= max(RANK_NAMES):
        return None
    values = zip(("deals", "reputation", "profit"), (settled, reputation, profit),
                 RANK_RULES[current + 1])
    return {key: (now, goal, min(1.0, max(0.0, now / goal))) for key, now, goal in values}


def relationship_after(score, grade, late):
    """정산 완료 시에만 호출한다."""
    delta = GRADE_DELTA[grade] - (LATE_PENALTY if late else 0)
    return max(0, min(100, score + delta))


def scale_reputation_delta(value):
    """Reduce positive reputation gains to 20%; leave penalties unchanged."""
    delta = int(value)
    if delta <= 0:
        return delta
    # Small gains may round to zero; reputation should reward consistent quality,
    # not rise automatically after every marginally successful transaction.
    return max(0, int(delta * REPUTATION_GAIN_MULTIPLIER + 0.5))


def relationship_label(score):
    for floor, label in ((80, "핵심 파트너"), (65, "우수 거래처"), (55, "신뢰 형성"), (40, "거래 시작")):
        if score >= floor:
            return label
    return "관계 악화"


def relationship_display_status(buyer, offer=None):
    """Return a Korean UI label; never expose internal boolean flags as text."""
    if not bool(buyer.get("unlocked", False)):
        return str(buyer.get("unlock_status_label") or f"회사 Lv.{int(buyer.get('required_rank', 1))}에서 해금")
    if offer:
        if bool(offer.get("is_recontract_recovery", False)):
            return "재계약 관계 회복 가능"
        if bool(offer.get("is_recovery", False)):
            return "관계 회복 거래 가능"
        if bool(offer.get("is_recontract", False)):
            return f"{int(offer.get('recontract_number', 1))}차 재계약 제안 가능"
        repeat_number = int(offer.get("repeat_number", 0) or 0)
        if repeat_number > 0:
            return f"{repeat_number}차 재주문 가능"
        if int(buyer.get("settled_deals", 0)) <= 0:
            return "첫 거래 제안 가능"
        return "거래 제안 가능"
    wait = int(buyer.get("recontract_wait_months", 0) or 0)
    if int(buyer.get("cycle_reorders_completed", 0) or 0) >= REORDERS_PER_CYCLE:
        if wait > 0:
            return f"재계약까지 {wait}개월"
        if int(buyer.get("relationship_score", 0)) < RECONTRACT_MIN_SCORE:
            return "재계약 관계 조건 미달"
        return "재계약 준비 완료"
    return str(buyer.get("relationship_status_label") or relationship_label(int(buyer.get("relationship_score", 0))))


def _percent(value, percent):
    return (value * percent + 50) // 100  # 정수 반올림(0.5는 올림)


def build_reorder(template, settled_deals, score, recontract_count=0):
    """현재 거래 사이클의 다음 재주문을 생성한다. 원본 템플릿은 변경하지 않는다."""
    number = int(settled_deals)
    if number not in REORDER_MIN_SCORE or score < REORDER_MIN_SCORE[number]:
        return None
    quantity_pct, price_pct = REORDER_PERCENT[number]
    cycle = int(recontract_count or 0)
    suffix = f"_RC{cycle}_R{number}" if cycle > 0 else f"_R{number}"
    offer = deepcopy(template)
    offer.update(
        id=f"{template['id']}{suffix}", source_offer_id=template["id"], buyer_id=template["id"],
        repeat_number=number, recontract_count=cycle, is_recontract=False,
        quantity=max(1, _percent(template["quantity"], quantity_pct)),
        target_unit_price=_percent(template["target_unit_price"], price_pct),
    )
    return offer


def build_recontract_offer(template, recontract_count, score):
    """2개월 휴지기와 관계도 조건을 통과한 거래처의 새 재계약 제안을 만든다.

    수량은 ±10%, 단가는 ±3%, 납기는 최대 하루 차이를 두며 바이어/회차 기반으로
    결정해 Streamlit 재실행 때 같은 제안 조건이 유지되도록 한다.
    """
    if int(score) < RECONTRACT_MIN_SCORE:
        return None
    cycle = max(1, int(recontract_count))
    seed = crc32(f"{template['id']}:{cycle}".encode("utf-8"))
    quantity_pct = 90 + seed % 21
    price_pct = 97 + (seed // 21) % 7
    deadline_delta = int((seed // 147) % 3) - 1
    offer = deepcopy(template)
    offer.update(
        id=f"{template['id']}_RC{cycle}", source_offer_id=template["id"], buyer_id=template["id"],
        repeat_number=0, recontract_number=cycle, recontract_count=cycle,
        is_recontract=True, is_recovery=False, is_recontract_recovery=False,
        offer_type="recontract",
        quantity=max(1, _percent(template["quantity"], quantity_pct)),
        target_unit_price=max(1, _percent(template["target_unit_price"], price_pct)),
        deadline_days=max(5, int(template["deadline_days"]) + deadline_delta),
        hook=f"{cycle}차 재계약 · 갱신된 거래 조건",
        description=(template.get("description", "") +
                     " 기존 거래 실적과 시장 상황을 반영해 주문량·단가·납기 조건을 새롭게 조정한 재계약 제안입니다."),
    )
    return offer


CASH_MILESTONES = (20_000_000, 30_000_000, 50_000_000, 100_000_000)  # 원하는 금액으로 수정


REPUTATION_MILESTONES = (60, 70, 80, 90)


def achievements(rank, reputation, cash, buyers):
    """지금 달성한 항목 [(묶음, 키, 문구)]. 각 묶음은 낮은 단계부터 담는다."""
    found = [("rank", f"rank:{n}", f"🏅 평판 {reputation}, '{RANK_NAMES[n]}'로 올랐습니다!")
             for n in range(2, rank + 1)]
    found += [("rep", f"rep:{m}", f"⭐ 회사 평판 {m}을 달성했습니다!")
              for m in REPUTATION_MILESTONES if reputation >= m]
    found += [("cash", f"cash:{m}", f"💰 보유 자금 {m:,}원을 달성했습니다!")
              for m in CASH_MILESTONES if cash >= m]
    for buyer_id, name, score in buyers:
        found += [(buyer_id, f"tier:{buyer_id}:{m}",
                   f"🤝 {name}와 '{relationship_label(m)}' 관계가 됐습니다!")
                  for m in (55, 65, 80) if score >= m]
    return found


RECOVERY_RELATIONSHIP_BONUS = 8


def build_recovery_offer(template, relationship_score, settled_deals=0, next_repeat_number=1):
    """A smaller deal that helps a buyer relationship recover before the next reorder."""
    from copy import deepcopy

    offer = deepcopy(template)
    is_recontract_recovery = int(next_repeat_number) <= 0
    offer.update(
        id=f"{template['id']}_RECOVERY_{int(settled_deals)}",
        source_offer_id=template["id"],
        buyer_id=template["id"],
        repeat_number=0,
        next_repeat_number=int(next_repeat_number),
        is_recovery=True,
        is_recontract_recovery=is_recontract_recovery,
        offer_type="recontract_recovery" if is_recontract_recovery else "recovery",
        quantity=max(1, (int(template["quantity"]) * 60 + 50) // 100),
        target_unit_price=max(1, (int(template["target_unit_price"]) * 97 + 50) // 100),
        deadline_days=int(template["deadline_days"]) + 2,
        risk_label="낮음" if template.get("risk_label") == "보통" else template.get("risk_label", "낮음"),
        description="이전 거래에서 멀어진 관계를 회복하기 위한 소규모 재거래 제안입니다. 약속을 지켜 신뢰를 다시 쌓아보세요.",
        hook="관계 회복 기회",
    )
    return offer
