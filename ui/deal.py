"""In-progress contract, decisions, and settlement result."""

import html as html_lib
import re

import streamlit as st

from core.game_data import COMPANY_POLICIES, EVENTS, SHIPPING, SUPPLIERS
from core.game_engine import (
    calculate_shipping_cost, calculate_supplier_cost, evaluate_contract,
)
from database import repository as repo
from ui import growth_view, icons
from ui.common import badge, html, money, rows



_LESSON_HIGHLIGHTS = {
    "계약 성사 가능성": "gold", "거래 성사": "gold", "판매 가격": "gold",
    "순이익": "mint", "이익": "mint", "수익": "mint", "매출": "mint",
    "고객 신뢰": "blue", "고객 만족": "blue", "관계도": "blue",
    "공급업체": "blue", "운송 방법": "blue", "상품 품질": "blue",
    "추가 비용": "coral", "운송 비용": "coral", "매입 비용": "coral",
    "손실": "coral", "지연": "coral", "납기": "gold", "배송 일정": "gold",
    "환율 변동": "coral", "환율": "coral", "안정성": "blue",
}
_LESSON_PATTERN = re.compile(
    "(" + "|".join(re.escape(term) for term in sorted(_LESSON_HIGHLIGHTS, key=len, reverse=True)) + ")"
)


def _highlight_lesson(text: str) -> str:
    """Highlight meaningful game terms while safely escaping dynamic text."""
    fragments = []
    for part in _LESSON_PATTERN.split(str(text)):
        if not part:
            continue
        tone = _LESSON_HIGHLIGHTS.get(part)
        safe = html_lib.escape(part)
        if tone:
            fragments.append(f'<mark class="tq-highlight tq-highlight--{tone}"><strong>{safe}</strong></mark>')
        else:
            fragments.append(safe)
    return "".join(fragments)


def _lesson_panel(result: dict) -> None:
    if result["profit"] >= 0 and result["days_late"] == 0:
        advice = "수익을 남기면서 약속한 일정도 지켰습니다. 이 전략을 다른 상품이나 시장에서도 활용할 수 있을지 살펴보세요."
    elif result["profit"] >= 0:
        advice = "이익은 남겼지만 배송 일정이 아쉬웠습니다. 다음에는 더 빠른 공급업체나 운송 방법을 선택해 볼 수 있습니다."
    else:
        advice = "이번 거래는 손실이 발생했습니다. 판매 가격을 높이거나 공급·운송 비용을 줄이는 전략을 검토해 보세요."

    lessons = [str(result.get("event_explanation", "이번 거래의 대응 결과를 확인하세요.")), advice]
    parts = []
    for index, lesson in enumerate(lessons, start=1):
        parts.append(
            f'<div class="tq-lesson-point"><span class="tq-lesson-number">{index:02d}</span>'
            f'<p>{_highlight_lesson(lesson)}</p></div>'
        )
    html('<div class="tq-lesson-body">' + "".join(parts) + '</div>')

def _timing(days, deadline) -> str:
    if days > deadline:
        return badge(f"{days - deadline}일 지연", "bad")
    spare = deadline - days
    return badge(f"기한 내 · 여유 {spare}일" if spare else "기한 내 · 여유 없음", "good" if spare else "warn")


def _shipping_days(code, logistics_level):
    # core.game_engine.evaluate_contract와 같은 계산
    return max(1, SHIPPING[code]["days"] - max(0, logistics_level))


def _supplier_cost(offer, code, company_policy="balanced", mastery_level=1):
    return calculate_supplier_cost(offer, code, company_policy, mastery_level)


def _shipping_cost(code, company_policy="balanced"):
    return calculate_shipping_cost(code, company_policy)


def _choose(state, key, code, next_step):
    state[key] = code
    state["step"] = next_step
    repo.save_active_contract(state)
    st.rerun()


def _card_head(icon, name, text=""):
    desc = f"<p>{text}</p>" if text else ""
    html(f'<div class="tq-choice">{icons.tag(icon, 160 if text else 128)}<h3>{name}</h3>{desc}</div>')


def _side(state, logistics):
    """왼쪽 현황판: 무엇을, 어디까지, 지금 돈과 일정은."""
    offer = state["offer"]
    name = icons.PRODUCTS.get(offer.get("source_offer_id", offer["id"]))
    now = {"supplier": 0, "shipping": 1, "event": 2, "result": 3}.get(state["step"], 0)
    chips = "".join(f'<span class="{"now" if i == now else "done" if i < now else ""}">{i + 1}. {step}</span>'
                    for i, step in enumerate(["공급업체", "운송 방법", "돌발 상황", "정산"]))
    days, cost = 0, 0
    if state["step"] in ("shipping", "event"):
        days += SUPPLIERS[state["supplier_code"]]["lead_days"]
        cost += _supplier_cost(
            offer, state["supplier_code"], state.get("company_policy", "balanced"),
            state.get("mastery_level", 1),
        )
    if state["step"] == "event":
        days += _shipping_days(state["shipping_code"], logistics)
        cost += _shipping_cost(state["shipping_code"], state.get("company_policy", "balanced"))
    left = state["quote_total"] - cost
    with st.container(border=True, key="card_side"):
        html(f'<div class="tq-side">{icons.tag(name, 128) if name else ""}<h3>{offer["product"]}</h3>'
             f'<small>{offer["buyer"]}</small></div><div class="tq-steps">{chips}</div>')
        rows(("계약 총액", money(state["quote_total"])),
             ("지금까지 비용", money(cost)),
             ("남은 금액", money(left), "good" if left > 0 else "bad"),
             ("일정 / 기한", f"{days}일 / {offer['deadline_days']}일"))
        html(growth_view.deal_badge(offer))
        objective = state.get("bonus_objective") or {}
        if objective:
            objective_icon = objective.get("icon", "bonus_on_time")
            html(f'<div class="tq-active-objective"><div class="tq-active-objective-icon">{icons.tag(objective_icon, 52)}</div>'
                 f'<div class="tq-active-objective-copy"><small>이번 거래 보너스 목표</small>'
                 f'<strong>{html_lib.escape(objective.get("title", "추가 목표"))}</strong>'
                 f'<span>{html_lib.escape(objective.get("description", "목표를 달성하면 보상을 받습니다."))}</span></div></div>')
        policy_name = state.get("company_policy", "balanced").replace("_", " ")
        st.caption(f"이번 달 경영 방침: {policy_name} · 상품 숙련도 Lv.{state.get('mastery_level', 1)}")


def render_active(state: dict) -> None:
    logistics = repo.get_company()["logistics_level"]
    # 왼쪽은 계약 요약과 진행 단계, 오른쪽은 현재 의사결정에 집중한다.
    side, main = st.columns([1, 3], gap="medium")
    with side:
        _side(state, logistics)
    with main:
        _decision(state, logistics)


def _decision(state, logistics):
    offer = state["offer"]
    if state["step"] == "supplier":
        st.markdown("## 상품을 어디서 확보할까요?")
        for column, (code, supplier) in zip(st.columns(len(SUPPLIERS), gap="medium"), SUPPLIERS.items()):
            with column.container(border=True, key=f"card_supplier_{code}"):
                _card_head(f"supplier_{code}", supplier["name"], supplier["tagline"])
                rows(("매입 비용", money(_supplier_cost(
                         offer, code, state.get("company_policy", "balanced"), state.get("mastery_level", 1)
                     ))),
                     ("준비 기간", f"{supplier['lead_days']}일"),
                     ("안정성", f"{supplier['reliability']} / 100"))
                if st.button("선택", key=f"choose_supplier_{code}", use_container_width=True):
                    _choose(state, "supplier_code", code, "shipping")

    elif state["step"] == "shipping":
        st.markdown("## 어떤 운송 방법을 이용할까요?")
        lead = SUPPLIERS[state["supplier_code"]]["lead_days"]
        for column, (code, shipping) in zip(st.columns(len(SHIPPING), gap="medium"), SHIPPING.items()):
            days = _shipping_days(code, logistics)
            with column.container(border=True, key=f"card_ship_{code}"):
                _card_head(f"ship_{code}", shipping["name"], shipping["tagline"])
                rows(("운송비", money(_shipping_cost(code, state.get("company_policy", "balanced")))),
                     ("운송 기간", f"{days}일"),
                     ("운송 안정성", f"{shipping['reliability']} / 100"))
                html(_timing(lead + days, offer["deadline_days"]))
                if st.button("선택", key=f"choose_shipping_{code}", use_container_width=True):
                    _choose(state, "shipping_code", code, "event")

    elif state["step"] == "event":
        event = EVENTS[offer["event_id"]]
        icon = event.get("icon", "event_port")
        with st.container(border=True, key="card_story"):
            html(f'<div class="tq-head">{icons.tag(icon, 112)}<div><h2>돌발 상황: {event["title"]}</h2>'
                 f'<small>{event["story"]}</small></div></div>')
        base_supplier_days = SUPPLIERS[state["supplier_code"]]["lead_days"]
        base_shipping_days = _shipping_days(state["shipping_code"], logistics)
        for column, (code, choice) in zip(st.columns(len(event["choices"]), gap="medium"), event["choices"].items()):
            with column.container(border=True, key=f"card_event_{code}"):
                _card_head(choice.get("icon", "choice_ignore"), choice["label"])
                detail_rows = [
                    ("추가 대응 비용", money(
                        int(choice.get("cost", 0))
                        + int(choice.get("supplier_cost_delta", 0))
                        + int(choice.get("shipping_cost_delta", 0))
                    )),
                    ("추가 지연", f"{choice.get('delay', 0)}일"),
                    ("예상 고객 평가", f"{choice.get('customer_score', 0)} / 20"),
                ]
                if choice.get("unit_price_multiplier") is not None:
                    before_price = int(state["quote_unit_price"])
                    after_price = round(before_price * float(choice["unit_price_multiplier"]))
                    revenue_delta = (after_price - before_price) * int(offer["quantity"])
                    detail_rows.extend([
                        ("판매 단가 변화", f"{money(before_price)} → {money(after_price)}"),
                        ("총매출 영향", money(revenue_delta)),
                    ])
                elif float(choice.get("revenue_multiplier", 1.0)) != 1.0:
                    multiplier = float(choice["revenue_multiplier"])
                    revenue_delta = round(int(state["quote_total"]) * (multiplier - 1.0))
                    label = "매출 환산액 영향" if offer.get("event_id") == "yen_depreciation" else "매출 영향"
                    detail_rows.extend([
                        ("매출 조정률", f"{(multiplier - 1.0) * 100:+.1f}%"),
                        (label, money(revenue_delta)),
                    ])
                if choice.get("quality_score_bonus"):
                    detail_rows.append(("품질 평가 보정", f"+{int(choice['quality_score_bonus'])}점"))
                if choice.get("shipping_days_delta"):
                    detail_rows.append(("운송 기간 변화", f"{int(choice['shipping_days_delta']):+d}일"))
                rows(*detail_rows)
                extension = int(choice.get("deadline_extension", 0)) + int(
                    COMPANY_POLICIES.get(state.get("company_policy", "balanced"), {}).get("delivery_bonus_days", 0))
                projected_shipping = max(1, base_shipping_days + int(choice.get("shipping_days_delta", 0)))
                projected_days = base_supplier_days + projected_shipping + int(choice.get("delay", 0))
                html(_timing(projected_days, offer["deadline_days"] + extension))
                if st.button("이 대응 선택", key=f"choose_event_{code}", use_container_width=True):
                    state["event_choice"] = code
                    result = evaluate_contract(
                        offer=offer,
                        quote_unit_price=state["quote_unit_price"],
                        supplier_code=state["supplier_code"],
                        shipping_code=state["shipping_code"],
                        event_choice=code,
                        logistics_level=logistics,
                        company_policy=state.get("company_policy", "balanced"),
                        mastery_level=state.get("mastery_level", 1),
                    )
                    change = repo.settle_contract(state, result)
                    if change is None:
                        st.rerun()
                    # 정산 후 확정된 보너스·월 고정비·현금 변동을 즉시 결과 화면에도 반영한다.
                    # repository가 DB에 저장한 결과와 현재 화면이 같은 값을 사용하도록 동기화한다.
                    settlement_fields = (
                        "bonus_objective_completed", "bonus_reward_cash", "bonus_reward_reputation",
                        "monthly_expenses", "monthly_expense_breakdown", "cash_before_settlement",
                        "cash_after_settlement", "cash_delta_after_overhead",
                        "reputation_delta_before_balance", "reputation_delta", "reputation_delta_total",
                    )
                    result.update({key: change[key] for key in settlement_fields if key in change})
                    st.session_state["last_result"] = {**state, "result": result, "step": "result", "status": "settled", "growth": change}
                    st.session_state["nav"] = "거래 결과"
                    st.rerun()


def render_result(state: dict) -> None:
    offer = state["offer"]
    result = state["result"]
    name = icons.PRODUCTS.get(offer.get("source_offer_id", offer["id"]))
    loss = "loss" if result["profit"] < 0 else ""
    product_art = icons.tag(name, 176) if name else ""
    html(
        '<section class="result-hero">'
        '<div class="result-illustrations">'
        f'<div class="result-grade-art">{icons.tag("grade_" + result["grade"].lower(), 208)}</div>'
        f'<div class="result-product-art">{product_art}</div>'
        '</div>'
        '<div class="result-identity">'
        '<small>TRADE SETTLEMENT</small><h2>거래 결과</h2>'
        f'<p>{offer["buyer"]}</p><strong>{offer["product"]}</strong>'
        '</div>'
        f'<div class="result-kpi"><span>이번 거래 순이익</span><b class="{loss}">{money(result["profit"])}</b></div>'
        f'<div class="result-kpi"><span>최종 거래 점수</span><b>{result["total_score"]}<small> / 100점</small></b></div>'
        '</section>'
    )
    delivery, relation = st.columns(2)
    with delivery:
        if result["days_late"]:
            st.warning(f"납품이 약속한 날짜보다 {result['days_late']}일 늦었습니다.")
        else:
            st.success(f"약속한 {result['deadline_days']}일 안에 납품했습니다. 실제 {result['total_days']}일")
    with relation:
        growth_view.result_notice(state)

    left, right = st.columns([1, 1], gap="large")
    with left.container(border=True, key="card_ledger"):
        st.markdown("#### 손익 계산")
        if int(result.get("unit_price_adjustment_total", 0)) != 0:
            rows(("가격 인하 전 매출", money(result.get("revenue_before_event", result["revenue"]))),
                 ("단가 인하 영향", money(result["unit_price_adjustment_total"])),
                 ("최종 매출", money(result["revenue"])),
                 ("상품 매입", money(-result["supplier_cost"])),
                 ("운송 비용", money(-result["shipping_cost"])),
                 ("돌발 상황 대응", money(-result["event_cost"])),
                 total=("거래 순이익", money(result["profit"]), "bad" if loss else "good"))
        else:
            rows(("거래 매출", money(result["revenue"])),
                 ("상품 매입", money(-result["supplier_cost"])),
                 ("운송 비용", money(-result["shipping_cost"])),
                 ("돌발 상황 대응", money(-result["event_cost"])),
                 total=("거래 순이익", money(result["profit"]), "bad" if loss else "good"))
        if result.get("unit_price_adjustment_total", 0) != 0:
            st.caption(
                f"판매 단가 {money(result['unit_price_before_event'])} → "
                f"{money(result['unit_price_after_event'])} · "
                f"총매출 {money(result['unit_price_adjustment_total'])} 변동"
            )
        if result.get("bonus_reward_cash"):
            st.success(f"보너스 목표 보상 +{money(result['bonus_reward_cash'])}")
        if result.get("monthly_expenses") is not None:
            costs = result.get("monthly_expense_breakdown", {})
            rows(("사무실 임대료", money(-costs.get("office_rent", 0))),
                 ("사무실 운영비", money(-costs.get("office_operations", 0))),
                 ("직원 급여", money(-costs.get("sales_salary", 0) - costs.get("logistics_salary", 0))),
                 total=("월 고정비", money(-result.get("monthly_expenses", 0)), "bad"))
            st.caption(f"이번 정산 후 회사 자금 변화: {money(result.get('cash_delta_after_overhead', 0))} · 다음 달 보유 자금 {money(result.get('cash_after_settlement', 0))}")
    with right.container(border=True, key="card_score"):
        st.markdown("#### 거래 성과")
        bars = ""
        for label, key, full in (("수익성", "profit_score", 35), ("납기 준수", "delivery_score", 25),
                                 ("상품·운송 안정성", "quality_score", 20), ("고객 대응", "customer_score", 20)):
            bars += (f'<div class="tq-score"><div><span>{label}</span><b>{result[key]} / {full}점</b></div>'
                     f'<i style="--v:{result[key] / full:.0%}"></i></div>')
        html(bars)

    with st.container(border=True, key="card_lesson"):
        st.markdown("#### 이번 거래에서 배운 점")
        _lesson_panel(result)

    objective = state.get("bonus_objective") or {}
    if objective:
        if result.get("bonus_objective_completed"):
            st.success(f"보너스 목표 달성: {objective.get('title', '추가 목표')} · {money(result.get('bonus_reward_cash', 0))} 보상")
        else:
            st.info(f"보너스 목표 미달성: {objective.get('title', '추가 목표')} · {objective.get('description', '')}")

    if st.button("다음 거래 기회 살펴보기", type="primary", use_container_width=True):
        st.session_state.pop("last_result", None)
        st.session_state["nav"] = "시장 탐색"
        st.rerun()
