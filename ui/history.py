"""Trade history page — a visual company trade archive."""

import html as html_lib
from datetime import datetime

import streamlit as st

from ui.common import html, money, page_header, stats, rows
from database import repository as repo
from ui import icons


def _date_label(value: str | None) -> str:
    if not value:
        return "날짜 정보 없음"
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed.strftime("%Y.%m.%d · %H:%M")
    except (TypeError, ValueError):
        return str(value)[:16].replace("T", " · ")


def _record_header(item: dict, index: int) -> str:
    state = item.get("state") or {}
    offer = state.get("offer") or {}
    status = item.get("status", "unknown")
    result = state.get("result") or {}
    product = html_lib.escape(str(offer.get("product", "상품 거래")))
    buyer = html_lib.escape(str(offer.get("buyer", "거래처 정보 없음")))
    market = html_lib.escape(str(offer.get("market", "시장 미상")))
    offer_id = offer.get("source_offer_id", offer.get("id", ""))
    product_icon = icons.PRODUCTS.get(offer_id)
    art = icons.tag(product_icon, 80) if product_icon else icons.tag("history", 80)
    repeat = int(offer.get("repeat_number", 0) or 0)
    quantity = offer.get("quantity")
    unit = str(offer.get("unit", ""))
    quantity_label = f"주문 {int(quantity):,}{unit}" if quantity is not None else "주문 수량 정보 없음"

    if status == "settled":
        status_text, status_class = "거래 완료", "settled"
        grade = str(result.get("grade", "-"))
        profit = money(item.get("profit", 0))
        score = f'{int(item.get("score", 0))}점'
        grade_art = icons.tag(f"grade_{grade.lower()}", 58) if grade in {"S", "A", "B", "C"} else ""
        outcome = f'<div class="tq-history-outcome"><strong>{html_lib.escape(profit)}</strong><span>{grade_art}<b>{html_lib.escape(grade)}등급 · {score}</b></span></div>'
    elif status == "lost":
        status_text, status_class = "제안 거절", "lost"
        outcome = '<div class="tq-history-outcome muted"><strong>계약 미성사</strong><span>다음 제안에서 전략을 바꿔보세요.</span></div>'
    else:
        status_text, status_class = "진행 중", "active"
        outcome = '<div class="tq-history-outcome muted"><strong>진행 중</strong><span>거래가 아직 정산되지 않았습니다.</span></div>'

    repeat_label = f'<span class="tq-history-chip repeat">{repeat}차 재주문</span>' if repeat else '<span class="tq-history-chip">최초 거래</span>'
    return (
        f'<div class="tq-history-card-head">'
        f'<div class="tq-history-product-art">{art}</div>'
        f'<div class="tq-history-main"><div class="tq-history-meta"><span>{_date_label(item.get("completed_at") or item.get("created_at"))}</span>'
        f'<span class="tq-history-status {status_class}">{status_text}</span></div>'
        f'<h3>{product}</h3><p>{buyer} · {market}</p><div class="tq-history-chips">{repeat_label}'
        f'<span class="tq-history-chip quantity">{html_lib.escape(quantity_label)}</span></div></div>'
        f'{outcome}</div>'
    )


def _record_details(item: dict) -> None:
    state = item.get("state") or {}
    offer = state.get("offer") or {}
    result = state.get("result") or {}
    status = item.get("status")
    with st.expander("거래 상세 보기", expanded=False):
        quantity = offer.get("quantity")
        quantity_text = f"{int(quantity):,}{offer.get('unit', '')}" if quantity is not None else "기록 없음"
        stats(("주문 수량", quantity_text),
              ("판매 제안 단가", money(state.get("quote_unit_price", 0))),
              ("제안 총액", money(state.get("quote_total", 0))),
              ("계약 가능성", f'{float(state.get("quote_probability", 0)):.1f}%'))
        if status == "settled" and result:
            if int(result.get("unit_price_adjustment_total", 0)) != 0:
                rows(("가격 인하 전 매출", money(result.get("revenue_before_event", result.get("revenue", 0)))),
                     ("단가 인하 영향", money(result.get("unit_price_adjustment_total", 0))),
                     ("최종 매출", money(result.get("revenue", 0))),
                     ("상품 매입", money(-result.get("supplier_cost", 0))),
                     ("운송 비용", money(-result.get("shipping_cost", 0))),
                     ("추가 대응 비용", money(-result.get("event_cost", 0))),
                     total=("최종 순이익", money(result.get("profit", item.get("profit", 0))),
                            "bad" if int(result.get("profit", item.get("profit", 0))) < 0 else "good"))
            else:
                rows(("거래 매출", money(result.get("revenue", 0))),
                     ("상품 매입", money(-result.get("supplier_cost", 0))),
                     ("운송 비용", money(-result.get("shipping_cost", 0))),
                     ("추가 대응 비용", money(-result.get("event_cost", 0))),
                     total=("최종 순이익", money(result.get("profit", item.get("profit", 0))),
                            "bad" if int(result.get("profit", item.get("profit", 0))) < 0 else "good"))
            if int(result.get("unit_price_adjustment_total", 0)) != 0:
                st.caption(
                    f"판매 단가 {money(result.get('unit_price_before_event', 0))} → "
                    f"{money(result.get('unit_price_after_event', 0))} · "
                    f"총매출 {money(result.get('unit_price_adjustment_total', 0))} 변동"
                )
            if result.get("monthly_expenses") is not None:
                st.caption(f"월 고정비 {money(result.get('monthly_expenses', 0))} · 정산 후 자금 변화 {money(result.get('cash_delta_after_overhead', 0))}")
            if result.get("bonus_objective_completed"):
                st.success(f"보너스 목표 달성: {state.get('bonus_objective', {}).get('title', '추가 목표')} · {money(result.get('bonus_reward_cash', 0))}")
            elif state.get("bonus_objective"):
                st.caption(f"보너스 목표: {state['bonus_objective'].get('title', '추가 목표')} · 미달성")
            if result.get("event_title"):
                st.caption(f"발생 사건: {result['event_title']}")
            if result.get("event_explanation"):
                st.caption(result["event_explanation"])
        elif status == "lost":
            st.caption(f'제안 당시 판정 결과: {state.get("quote_roll", "-")} / 100')


def _record(item: dict, index: int) -> None:
    with st.container(border=True, key=f"history_record_{index}"):
        html(_record_header(item, index))
        _record_details(item)


def render() -> None:
    page_header("거래 기록", "성공한 거래와 놓친 기회를 돌아보며 다음 전략을 세워보세요.")
    records = repo.get_history(50)
    settled = [r for r in records if r["status"] == "settled"]
    total = sum(r["profit"] for r in settled)
    average = f'{sum(r["score"] for r in settled) / len(settled):.0f}점' if settled else "-"
    lost = sum(r["status"] == "lost" for r in records)

    html(
        '<section class="tq-history-banner">'
        f'<div class="tq-history-banner-art">{icons.tag("history", 96)}</div>'
        '<div><span class="tq-section-kicker">TRADE ARCHIVE</span>'
        '<h2>우리 회사의 무역 연대기</h2>'
        '<p>지금까지의 도전과 성과를 모아보고, 다음 거래의 전략을 세워보세요.</p></div>'
        f'<div class="tq-history-banner-count"><strong>{len(records):02d}</strong><span>기록된 거래</span></div>'
        '</section>'
    )
    stats(("정산 완료", f"{len(settled)}건", "good"),
          ("제안 거절", f"{lost}건"),
          ("누적 순이익", money(total), "bad" if total < 0 else "good"),
          ("평균 거래 점수", average))

    if not records:
        with st.container(border=True, key="history_empty_state"):
            html(f'<div class="tq-history-empty">{icons.tag("empty_history", 224)}'
                 '<h3>아직 기록된 거래가 없습니다.</h3>'
                 '<p>첫 거래를 완료하면 이곳에 회사의 무역 연대기가 쌓입니다.</p></div>')
        return

    st.markdown("### 최근 거래 기록")
    st.caption("최근 50건 · 각 기록을 열어 거래 조건과 정산 내역을 확인할 수 있습니다.")
    # 넓은 화면에서는 두 장씩 배치해 기록을 게임 카드 컬렉션처럼 보여준다.
    for start in range(0, len(records), 2):
        columns = st.columns(2, gap="large")
        for column, (index, item) in zip(columns, enumerate(records[start:start + 2], start=start)):
            with column:
                _record(item, index)
