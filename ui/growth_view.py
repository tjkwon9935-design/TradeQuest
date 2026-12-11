"""회사 등급과 거래처 관계 표시. 계산은 core/growth.py와 repository가 맡는다."""

import html as html_lib

import streamlit as st

from core import growth
from core.game_data import OPPORTUNITIES
from database import repository as repo
from ui import icons
from ui.common import badge, html, money, stats


def _bar(label, value, percent):
    return (f'<div class="tq-score"><div><span>{label}</span><b>{value}</b></div>'
            f'<i style="--v:{percent:.0f}%"></i></div>')


def _rank_html(icon_size):
    info = repo.get_growth_summary()
    level = info["rank_level"]
    progress = growth.rank_progress(level, info["settled"], info["reputation"], info["profit"])
    goal_name = "최고 등급 달성" if progress is None else f"다음 등급: {growth.RANK_NAMES[level + 1]}"
    head = (f'<div class="tq-head">{icons.tag(f"rank_{level}", icon_size)}<div>'
            f'<h3>Lv.{level} {growth.RANK_NAMES[level]}</h3><small>{goal_name}</small></div></div>')
    if progress is None:
        return head
    deals, deal_goal, deal_ratio = progress["deals"]
    rep, rep_goal, rep_ratio = progress["reputation"]
    profit, profit_goal, profit_ratio = progress["profit"]
    profit_text = money(profit_goal)
    bars = (_bar("거래", f"{deals} / {deal_goal}건", deal_ratio * 100)
            + _bar("평판", f"{rep} / {rep_goal}", rep_ratio * 100)
            + _bar("누적 이익", f"{money(profit)} / {profit_text}", profit_ratio * 100))
    return f'{head}<div class="tq-rank">{bars}</div>'


def _buyer_cards(top=None, icon_size=96):
    offers = {o["buyer_id"]: o for o in repo.get_offers()}
    buyers = sorted(repo.get_relationships(), key=lambda b: -b["relationship_score"])
    cards = ""
    for buyer in buyers[:top]:
        score = buyer["relationship_score"]
        active_offer = offers.get(buyer["buyer_id"])
        status_text = growth.relationship_display_status(buyer, active_offer)
        if not buyer.get("unlocked", False):
            note = badge(status_text, "warn")
        elif active_offer and active_offer.get("is_recovery"):
            note = badge(status_text, "warn")
        elif active_offer and active_offer.get("repeat_number"):
            note = badge(status_text, "good")
        elif buyer.get("relationship_score", 50) < 40:
            note = badge("관계 회복 필요", "bad")
        else:
            note = f"{status_text} · 완료 {int(buyer['settled_deals'])}건"
        relation_icon = "relationship_recovery" if active_offer and active_offer.get("is_recovery") else "relationship_partner"
        cards += (
            f'<div><div class="tq-head">{icons.tag(icons.buyer(buyer["buyer_id"]), icon_size)}<div>'
            f'<span class="tq-name">{buyer["buyer_name"]}</span>'
            f'<small class="tq-buyer-relation-note">{icons.tag(relation_icon, 26)}{note}</small></div></div>'
            f'{_bar(growth.relationship_label(score), f"{score}점", score)}</div>'
        )
    return cards


def home_summary():
    """홈 하단 한 줄: 회사 등급 + 주요 거래처 3곳."""
    html(f'<div class="tq-grid home"><div>{_rank_html(80)}</div>{_buyer_cards(3, 80)}</div>')


def rank_panel():
    with st.container(border=True, key="card_rank"):
        html(_rank_html(80))


def buyers_panel():
    """회사 성장 탭의 거래처 네트워크를 등급별 게임 카드로 보여준다."""
    relationships = repo.get_relationships()
    offers = {item["buyer_id"]: item for item in repo.get_offers()}
    company = repo.get_company()
    templates = {item["id"]: item for item in OPPORTUNITIES}
    unlocked_count = sum(1 for item in relationships if item.get("unlocked", True))
    scores = [int(item["relationship_score"]) for item in relationships if item.get("unlocked", True)]
    average = round(sum(scores) / len(scores)) if scores else 0
    trusted = sum(1 for score in scores if score >= 80)

    html(
        '<section class="tq-growth-subhero tq-growth-buyer-subhero">'
        f'<div class="tq-growth-subhero-art">{icons.tag("buyers", 88)}</div>'
        '<div><span class="tq-section-kicker">BUYER NETWORK</span>'
        '<h2>일본 거래처 네트워크</h2>'
        '<p>회사 등급이 높아질수록 새로운 파트너가 합류합니다. 좋은 거래를 쌓아 장기적인 관계를 만들어 보세요.</p>'
        '</div></section>'
    )
    stats(
        ("전체 파트너", f"{len(relationships)}곳"),
        ("현재 해금", f"{unlocked_count}곳", "good" if unlocked_count else ""),
        ("평균 관계도", f"{average}점"),
        ("핵심 파트너", f"{trusted}곳", "good" if trusted else ""),
    )

    tier_info = {
        1: ("STARTER NETWORK", "일본 시장의 첫 파트너", "사업을 시작하고 첫 수출 거래를 만들 수 있는 거래처"),
        2: ("GROWING NETWORK", "거래 네트워크 확장", "회사의 성장과 함께 더 다양한 주문을 제공하는 거래처"),
        3: ("ADVANCED NETWORK", "주요 유통·산업 파트너", "대량 주문과 전문 분야 거래를 기대할 수 있는 파트너"),
    }
    for rank in (1, 2, 3):
        tier_buyers = [item for item in relationships if int(item.get("required_rank", 1)) == rank]
        tier_buyers.sort(key=lambda item: (-int(item["relationship_score"]), item["buyer_name"]))
        if not tier_buyers:
            continue
        kicker, title, description = tier_info[rank]
        current = int(company["rank_level"]) >= rank
        status_text = "해금 완료" if current else f"회사 Lv.{rank}에서 해금"
        html(
            '<div class="tq-growth-tier-heading">'
            '<div><span class="tq-section-kicker">'
            f'{kicker}</span><h3>Lv.{rank} · {title}</h3>'
            f'<p>{description}</p></div>'
            f'<span class="tq-growth-tier-state {"open" if current else "locked"}">{status_text}</span>'
            '</div>'
        )
        for row_start in range(0, len(tier_buyers), 3):
            columns = st.columns(3, gap="medium")
            for column, buyer in zip(columns, tier_buyers[row_start:row_start + 3]):
                buyer_id = buyer["buyer_id"]
                score = max(0, min(100, int(buyer["relationship_score"])))
                unlocked = bool(buyer.get("unlocked", True))
                offer = offers.get(buyer_id)
                template = templates.get(buyer_id, {})
                relation_tone = "bad" if score < 40 else "warn" if score < 55 else "good"
                buyer_status = growth.relationship_display_status(buyer, offer)
                if not unlocked:
                    offer_status = "회사 등급 조건을 달성하면 거래할 수 있습니다"
                elif offer and offer.get("is_recontract"):
                    offer_status = f"{offer.get('recontract_number', 1)}차 재계약 제안이 도착했습니다"
                elif offer and offer.get("is_recontract_recovery"):
                    offer_status = f"재계약 전 관계도 {growth.RECONTRACT_MIN_SCORE}점을 회복하세요"
                elif offer and offer.get("is_recovery"):
                    offer_status = "작은 거래로 신뢰를 회복하세요"
                elif offer and offer.get("repeat_number"):
                    offer_status = "새로운 재주문이 도착했습니다"
                elif offer:
                    offer_status = "거래 제안을 검토할 수 있습니다"
                elif int(buyer.get("cycle_reorders_completed", 0)) >= growth.REORDERS_PER_CYCLE:
                    wait = int(buyer.get("recontract_wait_months", 0))
                    offer_status = (f"재계약까지 {wait}개월 대기" if wait > 0 else
                                    "관계도 {growth.RECONTRACT_MIN_SCORE}점 이상이면 재계약 가능" if score < growth.RECONTRACT_MIN_SCORE else
                                    "재계약 제안을 확인할 수 있습니다")
                else:
                    offer_status = "거래 실적과 관계도를 관리하세요"

                product_icon = icons.PRODUCTS.get(buyer_id)
                buyer_icon = icons.buyer(buyer_id)
                with column:
                    with st.container(border=True, key=f"growth_buyer_{buyer_id}"):
                        html(
                            f'<article class="tq-growth-buyer-card {"locked" if not unlocked else ""}">'
                            '<div class="tq-growth-buyer-top">'
                            f'<div class="tq-growth-buyer-art">{icons.tag(buyer_icon, 76)}</div>'
                            '<div class="tq-growth-buyer-name">'
                            f'<small>{html_lib.escape(template.get("market", "일본"))} BUYER</small>'
                            f'<strong>{html_lib.escape(buyer["buyer_name"])}</strong>'
                            f'<span>{html_lib.escape(template.get("product", buyer.get("product", "거래 상품")))}</span>'
                            '</div>'
                            f'<div class="tq-growth-buyer-product">{icons.tag(product_icon, 42) if product_icon else ""}</div>'
                            '</div>'
                            '<div class="tq-growth-buyer-meter">'
                            f'<div><span>{html_lib.escape(growth.relationship_label(score))}</span>'
                            f'<b>{score}<small> / 100</small></b></div>'
                            f'<i class="{relation_tone}" style="width:{score}%"></i>'
                            '</div>'
                            '<div class="tq-growth-buyer-meta">'
                            f'<span>완료 거래 <b>{int(buyer["settled_deals"])}건</b></span>'
                            f'<span class="{relation_tone}">{html_lib.escape(buyer_status)}</span>'
                            '</div>'
                            f'<p class="tq-growth-buyer-note">{html_lib.escape(offer_status)}</p>'
                            '</article>'
                        )
    


def deal_badge(offer) -> str:
    """거래 제목 옆에 붙이는 배지 HTML."""
    score = repo.get_relationship(offer)["relationship_score"]
    number = offer.get("repeat_number", 0)
    if offer.get("is_recontract"):
        kind = badge(f"{offer.get('recontract_number', 1)}차 재계약", "good")
    elif offer.get("is_recontract_recovery"):
        kind = badge("재계약 관계 회복", "warn")
    elif offer.get("is_recovery"):
        kind = badge("관계 회복 거래", "warn")
    else:
        kind = badge(f"{number}차 재주문", "good") if number else badge("최초 거래")
    return kind + badge(f"관계도 {score}점 · {growth.relationship_label(score)}")


def result_notice(state):
    change = state.get("growth")
    if not change:
        return
    if change["rank_after"] > change["rank_before"]:
        st.success(f"🎉 승급! Lv.{change['rank_after']} {growth.RANK_NAMES[change['rank_after']]}")
    text = f"거래처 관계도 {change['score_before']} → {change['score_after']}점"
    if change.get("recontract_started"):
        st.info(f"{text} · 3차 재주문을 완료했습니다. {change.get('recontract_available_month')}개월 차부터 관계도 조건을 충족하면 재계약할 수 있습니다.")
    elif change.get("recontract_count") and change.get("cycle_reorders_completed") == 0:
        st.success(f"{text} · {change['recontract_count']}차 재계약이 체결되어 새로운 거래 사이클이 시작됐습니다.")
    elif change["reorder_unlocked"]:
        st.success(f"{text} · {change['reorder_unlocked']}차 재주문이 열렸습니다.")
    else:
        st.info(text)
