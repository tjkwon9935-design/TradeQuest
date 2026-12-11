"""거래처 보기: 거래처별 관계도, 거래 실적, 재주문 가능 여부를 한눈에 보여준다."""

import html as html_lib

import streamlit as st

from core import growth
from core.game_data import OPPORTUNITIES
from database import repository as repo
from ui import icons
from ui.common import badge, html, money, page_header, stats


TEMPLATES = {item["id"]: item for item in OPPORTUNITIES}


def _relationship_bar(score: int, recovery: bool = False) -> str:
    score = max(0, min(100, int(score)))
    label = growth.relationship_label(score)
    tone = "bad" if score < 40 else "warn" if score < 55 else "good"
    relation_icon = "relationship_recovery" if recovery else "relationship_partner"
    return (
        f'<div class="tq-buyer-meter {tone}">'
        f'<div class="tq-buyer-meter-head"><span>{icons.tag(relation_icon, 30)}{label}</span><strong>{score}<small> / 100</small></strong></div>'
        f'<div class="tq-buyer-meter-track"><i style="width:{score}%"></i></div>'
        '</div>'
    )


def _open_offer(offer_id: str) -> None:
    st.session_state["market_pick"] = offer_id
    st.session_state["market_view"] = "전체"
    st.session_state["nav"] = "시장 탐색"


def _buyer_card(buyer: dict, offer: dict | None, index: int, active_contract) -> None:
    buyer_id = buyer["buyer_id"]
    template = TEMPLATES.get(buyer_id, {})
    score = int(buyer["relationship_score"])
    product_icon = icons.PRODUCTS.get(buyer_id)
    city_icon = icons.buyer(buyer_id)
    settled = int(buyer["settled_deals"])
    repeats = int(buyer.get("repeat_deals_completed", 0))
    unlocked = bool(buyer.get("unlocked", True))
    status_text = growth.relationship_display_status(buyer, offer)
    status_tone = ("bad" if score < 40 else "warn" if score < 55 else "good") if unlocked else "muted"

    with st.container(border=True, key=f"card_buyer_{index}_{buyer_id}"):
        html(
            f'<div class="tq-buyer-card-head {"" if unlocked else "locked"}'>
            f'<div class="tq-buyer-avatar">{icons.tag(city_icon, 144)}</div>'
            '<div class="tq-buyer-identity">'
            f'<span class="tq-section-kicker">{html_lib.escape(template.get("market", buyer.get("market_name", "일본")))} BUYER</span>'
            f'<h3>{html_lib.escape(buyer["buyer_name"])}</h3>'
            f'<p>{html_lib.escape(template.get("product", "거래 상품 미정"))}</p>'
            f'{badge(status_text, status_tone)}'
            '</div>'
            f'<div class="tq-buyer-product">{icons.tag(product_icon, 76) if product_icon else ""}</div>'
            '</div>'
        )
        html(_relationship_bar(score, bool(offer and offer.get("is_recovery"))))
        stats(
            ("완료 거래", f"{settled}건"),
            ("반복 거래", f"{repeats}회"),
            ("재계약 횟수", f"{int(buyer.get('recontract_count', 0))}회"),
            ("다음 제안", "가능" if offer else (f"{int(buyer.get('recontract_wait_months', 0))}개월 대기" if int(buyer.get('recontract_wait_months', 0)) else "대기 중"), "good" if offer else ""),
        )
        with st.expander("거래처 상세 정보", expanded=False):
            html(
                '<div class="tq-buyer-detail-grid">'
                f'<div><small>거래 성향</small><strong>{html_lib.escape(template.get("buyer_style", "균형형"))}</strong></div>'
                f'<div><small>주요 선호</small><strong>{html_lib.escape(template.get("buyer_preference", "정보 없음"))}</strong></div>'
                f'<div><small>주요 거래 상품</small><strong>{html_lib.escape(template.get("product", "정보 없음"))}</strong></div>'
                f'<div><small>기본 납품 기한</small><strong>{int(template.get("deadline_days", 0))}일</strong></div>'
                f'<div><small>거래 위험도</small><strong>{html_lib.escape(template.get("risk_label", "정보 없음"))}</strong></div>'
                '</div>'
                f'<p class="tq-buyer-description">{html_lib.escape(template.get("description", "등록된 거래처 정보입니다."))}</p>'
            )
        if not unlocked:
            st.button(f"회사 Lv.{buyer.get('required_rank', 1)} 달성 시 해금",
                      key=f"buyer_locked_{buyer_id}", use_container_width=True, disabled=True)
        elif offer:
            if offer.get("is_recovery"):
                label = "관계 회복 거래 확인하기"
            elif offer.get("repeat_number"):
                label = f"{offer['repeat_number']}차 재주문 확인하기"
            else:
                label = "신규 거래 제안 확인하기"
            st.button(label, key=f"buyer_offer_{buyer_id}", type="primary",
                      use_container_width=True, disabled=bool(active_contract),
                      on_click=_open_offer, args=(offer["id"],))
        else:
            wait = int(buyer.get("recontract_wait_months", 0) or 0)
            if int(buyer.get("cycle_reorders_completed", 0) or 0) >= growth.REORDERS_PER_CYCLE and wait > 0:
                unavailable_label = f"재계약까지 {wait}개월"
            elif int(buyer.get("cycle_reorders_completed", 0) or 0) >= growth.REORDERS_PER_CYCLE and score < growth.RECONTRACT_MIN_SCORE:
                unavailable_label = f"관계도 {growth.RECONTRACT_MIN_SCORE}점 회복 필요"
            else:
                unavailable_label = "현재 제안 가능한 거래 없음"
            st.button(unavailable_label, key=f"buyer_no_offer_{buyer_id}",
                      use_container_width=True, disabled=True)


def render() -> None:
    page_header("거래처 보기", "바이어와 쌓은 신뢰가 다음 거래 기회로 이어집니다.")

    relationships = repo.get_relationships()
    offers = {item["buyer_id"]: item for item in repo.get_offers()}
    active = repo.load_active_contract()
    scores = [int(item["relationship_score"]) for item in relationships]
    repeat_count = sum(1 for item in offers.values() if item.get("repeat_number", 0) > 0 or item.get("is_recontract") or item.get("is_recontract_recovery"))
    recontract_ready = sum(1 for item in offers.values() if item.get("is_recontract"))
    key_partners = sum(1 for score in scores if score >= 80)
    average = round(sum(scores) / len(scores)) if scores else 0

    html(
        '<section class="tq-buyer-banner">'
        '<div class="tq-buyer-banner-art">' + icons.tag("buyers", 112) + '</div>'
        '<div><span class="tq-section-kicker">BUYER RELATIONSHIP CENTER</span>'
        '<h2>함께 성장하는 거래 파트너</h2>'
        '<p>좋은 거래 경험을 쌓아 더 큰 주문과 재거래 기회를 만들어 보세요.</p></div>'
        '</section>'
    )
    stats(
        ("등록 거래처", f"{len(relationships)}곳"),
        ("평균 관계도", f"{average}점"),
        ("핵심 파트너", f"{key_partners}곳", "good" if key_partners else ""),
        ("열린 재거래", f"{repeat_count}건", "good" if repeat_count else ""),
    )

    st.markdown("### 거래처 관계 현황")
    st.caption(f"재주문 3회를 마친 거래처는 {growth.RECONTRACT_COOLDOWN_MONTHS}개월의 준비 기간 후 재계약할 수 있습니다. 재계약에는 관계도 {growth.RECONTRACT_MIN_SCORE}점 이상이 필요합니다.")
    if recontract_ready:
        st.success(f"새로운 재계약 제안 {recontract_ready}건이 도착했습니다.")
    order = sorted(relationships, key=lambda item: (-int(item["relationship_score"]), item["buyer_name"]))
    for start in range(0, len(order), 3):
        columns = st.columns(3, gap="medium")
        for column, buyer in zip(columns, order[start:start + 3]):
            with column:
                _buyer_card(buyer, offers.get(buyer["buyer_id"]), start + order[start:start + 3].index(buyer), active)
