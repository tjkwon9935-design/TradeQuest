"""Market board: ranked buyers, monthly trends, counteroffers and recovery trades."""

import html as html_lib

import streamlit as st

from core.game_data import COMPANY_POLICIES
from core.game_engine import (
    build_contract_state, buyer_counteroffer, mastery_probability_bonus,
    quote_probability, resolve_quote, QUOTE_MIN_PRICE_RATIO, QUOTE_MAX_PRICE_RATIO,
)
from database import repository as repo
from core import growth
from ui import growth_view, icons
from ui.common import badge, html, money, page_header, stats

RISK_TONE = {"낮음": "good", "보통": "warn", "높음": "bad"}
RISK_DOT = {"낮음": "🟢", "보통": "🟡", "높음": "🔴"}


def _pick(offer_id):
    st.session_state["market_pick"] = offer_id


def _set_market_view(view: str) -> None:
    st.session_state["market_view"] = view


def _market_filters() -> str:
    options = ("전체", "신규 거래", "재주문", "재계약")
    current = st.session_state.get("market_view", "전체")
    if current not in options:
        current = "전체"
        st.session_state["market_view"] = current
    with st.container(key="market_filter_buttons"):
        columns = st.columns(4, gap="small")
        for column, option in zip(columns, options):
            column.button(option, key=f"market_filter_{option}",
                          type="primary" if current == option else "secondary",
                          use_container_width=True, on_click=_set_market_view, args=(option,))
    return st.session_state.get("market_view", current)


def _mastery_and_modifiers(offer: dict, company: dict):
    level = repo.get_product_mastery_level(offer.get("product_group", "food"))
    policy = COMPANY_POLICIES.get(company.get("company_policy", "balanced"), COMPANY_POLICIES["balanced"])
    recovery_bonus = 8 if offer.get("is_recovery") else 0
    return level, policy, recovery_bonus


def _begin_trade(offer: dict, quote: int, chance: float, company: dict, accepted_by_counter: bool = False):
    mastery_level = repo.get_product_mastery_level(offer.get("product_group", "food"))
    quote_result = {"probability": 100.0 if accepted_by_counter else chance,
                    "roll": 1 if accepted_by_counter else 0,
                    "won": True, "counteroffer_accepted": accepted_by_counter}
    state = build_contract_state(
        offer, quote, quote_result, previous_event_id=repo.get_last_event_id(),
        company_policy=company.get("company_policy", "balanced"), mastery_level=mastery_level,
    )
    if not repo.create_active_contract(state):
        st.warning("이미 진행 중이거나 완료한 거래입니다.")
        st.stop()
    st.session_state.pop("pending_counteroffer", None)
    st.session_state["toast"] = (f"{offer['buyer']}의 역제안을 수락했습니다." if accepted_by_counter
                                  else f"{offer['buyer']}가 거래 제안을 수락했습니다!")
    st.session_state["nav"] = "진행 중 거래"
    st.rerun()


def _render_counteroffer(company: dict) -> None:
    pending = st.session_state.get("pending_counteroffer")
    if not pending:
        return
    offer = pending["offer"]
    counter = pending["counter"]
    html(
        '<section class="tq-counteroffer">'
        '<div class="tq-counteroffer-kicker">BUYER COUNTEROFFER</div>'
        f'<h3>{html_lib.escape(offer["buyer"])}의 역제안</h3>'
        f'<p>{html_lib.escape(counter["message"])} 최초 제안은 거절됐지만 거래를 이어갈 수 있습니다.</p>'
        f'<div class="tq-counteroffer-prices"><div><small>내가 제안한 단가</small><strong>{money(pending["quote"])}</strong></div>'
        f'<div><small>바이어 역제안 단가</small><strong class="tq-counteroffer-value">{money(counter["unit_price"])}</strong></div></div>'
        '</section>'
    )
    accept_col, decline_col = st.columns(2, gap="medium")
    if accept_col.button("역제안 수락하고 거래 진행", type="primary", use_container_width=True,
                         key="accept_buyer_counteroffer"):
        _begin_trade(offer, int(counter["unit_price"]), 100.0, company, accepted_by_counter=True)
    if decline_col.button("역제안 거절", use_container_width=True, key="decline_buyer_counteroffer"):
        lost = build_contract_state(
            offer, int(pending["quote"]),
            {"probability": pending["chance"], "roll": pending["roll"], "won": False},
            previous_event_id=repo.get_last_event_id(), company_policy=company.get("company_policy", "balanced"),
            mastery_level=repo.get_product_mastery_level(offer.get("product_group", "food")),
        )
        effects = repo.record_lost_quote(lost)
        st.session_state.pop("pending_counteroffer", None)
        st.session_state["last_quote_feedback"] = (
            f"역제안을 거절했습니다. 회사 평판 {effects['company_reputation_before']}→"
            f"{effects['company_reputation_after']}점, 거래처 관계도 "
            f"{effects['buyer_relationship_before']}→{effects['buyer_relationship_after']}점으로 변경되었습니다."
        )
        st.rerun()


def _offer_list(offers, selected):
    css = ""
    for offer in offers:
        key = f"pick_{offer['id']}"
        name = icons.PRODUCTS.get(offer["source_offer_id"])
        if name:
            css += (f'.st-key-{key} button::before{{content:"";width:5rem;height:5rem;flex:none;'
                    f'background:url("{icons.uri(name)}") center/contain no-repeat;image-rendering:pixelated}}')
    html(f"<style>{css}</style>")
    for index, offer in enumerate(offers):
        if index % 3 == 0:
            columns = st.columns(3)
        if offer.get("is_recontract"):
            type_label = f" ♻️ {offer.get('recontract_number', 1)}차 재계약"
        elif offer.get("is_recontract_recovery"):
            type_label = " 🛟 재계약 관계 회복"
        elif offer.get("is_recovery"):
            type_label = " 🛟 관계 회복"
        elif offer.get("repeat_number"):
            type_label = f" 🔁 {offer['repeat_number']}차 재주문"
        else:
            type_label = " · 신규"
        columns[index % 3].button(
            f"**{offer['product']}**{type_label}  \n{money(offer['target_unit_price'])}  \n"
            f"{RISK_DOT.get(offer['risk_label'], '🔴')} 위험 {offer['risk_label']} · {offer['deadline_days']}일",
            key=f"pick_{offer['id']}", on_click=_pick, args=(offer["id"],),
            type="primary" if offer["id"] == selected else "secondary", use_container_width=True,
        )


def _proposal(offer, company):
    with st.container(border=True, key=f"card_offer_{offer['id']}"):
        name = icons.PRODUCTS.get(offer["source_offer_id"])
        relation = repo.get_relationship(offer)
        html(f'<div class="tq-head">{icons.tag(name, 112) if name else ""}'
             f'{icons.tag(icons.buyer(offer["buyer_id"]), 112)}<div><h3>{offer["flag"]} {html_lib.escape(offer["product"])}</h3>'
             f'<small>{html_lib.escape(offer["market"])} · {html_lib.escape(offer["buyer"])} · {html_lib.escape(offer["hook"])}</small></div></div>')
        html(badge(f"위험 {offer['risk_label']}", RISK_TONE.get(offer["risk_label"], "bad"))
             + growth_view.deal_badge(offer)
             + (badge("재계약 관계 회복", "warn") if offer.get("is_recontract_recovery") else "")
             + (badge("관계 회복 거래", "warn") if offer.get("is_recovery") and not offer.get("is_recontract_recovery") else ""))
        st.write(offer["description"])
        stats(("주문 수량", f"{offer['quantity']:,}{offer['unit']}"),
              ("희망 단가", money(offer["target_unit_price"])), ("납품 기한", f"{offer['deadline_days']}일"))
        note = f"바이어 선호: {offer['buyer_preference']}"
        if offer.get("repeat_number") or offer.get("is_recontract"):
            base = next(o for o in repo.OPPORTUNITIES if o["id"] == offer["buyer_id"])
            note += (f" · 기본 조건 대비 수량 {base['quantity']} → {offer['quantity']}, "
                     f"단가 {money(base['target_unit_price'])} → {money(offer['target_unit_price'])}")
        if offer.get("is_recontract"):
            note += f" · {offer['recontract_number']}차 재계약: 주문량 ±10%, 단가 ±3% 범위에서 조정"
        elif offer.get("is_recontract_recovery"):
            note += f" · 재계약 전 관계도 {growth.RECONTRACT_MIN_SCORE}점을 회복하면 재계약 제안을 받을 수 있습니다."
        st.caption(note)

        trend = offer.get("market_trend") or {}
        modifier = float(offer.get("market_modifier", 0))
        if trend:
            st.caption(f"이번 달 시장 동향: {trend['title']} · 제안 성사율 보정 {modifier:+.0f}%p")

        quote = int(st.number_input(
            f"우리 판매 제안 가격 (1{offer['unit']}당, 원)", min_value=max(1, int(offer["target_unit_price"] * QUOTE_MIN_PRICE_RATIO)),
            max_value=int(offer["target_unit_price"] * QUOTE_MAX_PRICE_RATIO), value=int(offer["target_unit_price"]),
            step=500, key=f"quote_price_{offer['id']}",
        ))
        mastery_level, policy, recovery_bonus = _mastery_and_modifiers(offer, company)
        chance = quote_probability(
            offer["target_unit_price"], quote, company["reputation"], company["sales_level"],
            market_modifier=modifier, mastery_bonus=mastery_probability_bonus(mastery_level),
            policy_bonus=float(policy.get("quote_bonus", 0)), recovery_bonus=recovery_bonus,
        )
        total = quote * offer["quantity"]
        rough = total - (offer["base_unit_cost"] * offer["quantity"] + 150_000)
        stats(("제안 총액", money(total)),
              ("계약 성사율", f"{chance:.1f}%", "good" if chance >= 70 else "bad" if chance < 45 else ""),
              ("단순 예상 차액", money(rough), "good" if rough > 0 else "bad"))
        st.caption(f"상품 전문성 Lv.{mastery_level} · 이번 달 경영 방침: {policy['name']}")
        html('<div class="market-submit-gap" aria-hidden="true"></div>')
        if st.button("이 가격으로 거래 제안하기", key=f"submit_offer_{offer['id']}", type="primary", use_container_width=True):
            _submit(offer, company, quote, chance)


def _submit(offer, company, quote, chance):
    relation = repo.get_relationship(offer)
    mastery_level, policy, recovery_bonus = _mastery_and_modifiers(offer, company)
    result = resolve_quote(
        offer["target_unit_price"], quote, company["reputation"], company["sales_level"],
        market_modifier=float(offer.get("market_modifier", 0)),
        mastery_bonus=mastery_probability_bonus(mastery_level),
        policy_bonus=float(policy.get("quote_bonus", 0)), recovery_bonus=recovery_bonus,
    )
    if result["won"]:
        _begin_trade(offer, quote, chance, company)
    counter = buyer_counteroffer(offer["target_unit_price"], quote, relation["relationship_score"])
    if counter:
        st.session_state["pending_counteroffer"] = {
            "offer": offer, "quote": int(quote), "chance": float(result["probability"]),
            "roll": int(result["roll"]), "counter": counter,
        }
        st.rerun()
    state = build_contract_state(
        offer, quote, {"probability": result["probability"], "roll": result["roll"], "won": False},
        previous_event_id=repo.get_last_event_id(), company_policy=company.get("company_policy", "balanced"),
        mastery_level=mastery_level,
    )
    impact = repo.record_lost_quote(state)
    st.session_state["last_quote_feedback"] = (
        f"{offer['buyer']}가 제안을 거절했습니다. 성사 확률 {result['probability']:.1f}%였습니다. "
        f"회사 평판 {impact['company_reputation_before']}→{impact['company_reputation_after']}점, "
        f"거래처 관계도 {impact['buyer_relationship_before']}→{impact['buyer_relationship_after']}점으로 변경되었습니다."
    )
    st.rerun()


def _locked_offers_panel(locked):
    if not locked:
        return
    st.markdown("### 다음 등급에서 만날 거래처")
    st.caption("회사 등급을 올리면 새로운 일본 바이어의 사업 제안이 열립니다.")
    for start in range(0, len(locked), 3):
        columns = st.columns(3, gap="medium")
        for column, offer in zip(columns, locked[start:start + 3]):
            with column.container(border=True):
                html(f'<div class="tq-locked-buyer">{icons.tag(icons.buyer(offer["id"]), 84)}'
                     f'<div><strong>{html_lib.escape(offer["buyer"])}</strong>'
                     f'<small>{html_lib.escape(offer["product"])} · 회사 Lv.{offer["required_rank"]} 해금</small></div>'
                     '<span class="tq-lock-label">🔒 잠김</span></div>')


def render() -> None:
    company = repo.get_company()
    page_header("시장 탐색", "상품과 거래 조건을 비교하고, 우리 회사에 맞는 기회를 선택하세요.")
    feedback = st.session_state.pop("last_quote_feedback", None)
    if feedback:
        st.warning(feedback)
    _render_counteroffer(company)

    offers = repo.get_offers()
    locked = repo.get_locked_offers()
    trend = offers[0].get("market_trend") if offers else None
    if trend:
        html(
            '<section class="tq-market-trend">'
            f'<div class="tq-market-trend-icon">{icons.tag(trend.get("icon", "market"), 64)}</div>'
            f'<div><small>MONTH {company["current_month"]} MARKET TREND</small>'
            f'<h3>{html_lib.escape(trend["title"])}</h3><p>{html_lib.escape(trend["story"])}</p></div>'
            '</section>'
        )

    left, right = st.columns([1, 1], gap="medium")
    with left:
        with st.container(key="market_offer_panel"):
            view = _market_filters()
            if view == "신규 거래":
                visible = [o for o in offers if not o["repeat_number"] and not o.get("is_recovery") and not o.get("is_recontract")]
            elif view == "재주문":
                visible = [o for o in offers if o.get("repeat_number") or (o.get("is_recovery") and not o.get("is_recontract_recovery"))]
            elif view == "재계약":
                visible = [o for o in offers if o.get("is_recontract") or o.get("is_recontract_recovery")]
            else:
                visible = offers
            if not visible:
                icons.show("empty_trade", 112)
                st.info("현재 이 분류에서 열려 있는 제안이 없습니다. 회사 성장과 거래처 관계를 확인하세요.")
                selected = None
            else:
                selected = next((o for o in visible if o["id"] == st.session_state.get("market_pick")), visible[0])
                _offer_list(visible, selected["id"])
    with right:
        if selected:
            with st.container(key="market_detail_panel"):
                _proposal(selected, company)
        else:
            st.info("왼쪽에서 거래 제안을 선택하면 상세 조건을 확인할 수 있습니다.")
    _locked_offers_panel(locked)
