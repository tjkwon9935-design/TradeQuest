"""지속형 알림 센터: 거래, 회사 성장, 거래처 관계 이벤트를 읽기 쉽게 보여준다."""

import html as html_lib
from datetime import datetime

import streamlit as st

from database import repository as repo
from ui import icons
from ui.common import html, page_header


CATEGORY = {
    "trade": ("거래", "deal", "trade"),
    "company": ("회사", "growth", "company"),
    "buyer": ("거래처", "buyers", "buyer"),
    "system": ("안내", "info", "system"),
}
FILTERS = ("전체", "읽지 않음", "읽음")
ALLOWED_TARGETS = {
    "홈", "시장 탐색", "진행 중 거래", "거래 결과", "회사 현황",
    "거래처 보기", "거래 기록", "무역 가이드", "설정",
}


def _date(value: str) -> str:
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt.astimezone().strftime("%Y.%m.%d  %H:%M")
    except (TypeError, ValueError):
        return str(value or "")[:16]


def _set_filter(value: str) -> None:
    """필터 버튼의 callback에서 실행해 위젯 생성 이후 상태 변경 문제를 피한다."""
    st.session_state["notification_filter"] = value if value in FILTERS else "전체"


def _open_target(notification_id: int, target_page: str) -> None:
    repo.mark_notification_read(notification_id)
    st.session_state["nav"] = target_page if target_page in ALLOWED_TARGETS else "알림"


def _mark_read(notification_id: int) -> None:
    repo.mark_notification_read(notification_id)


def _mark_all_read() -> None:
    repo.mark_all_notifications_read()


def _summary(total: int, unread: int, read: int) -> None:
    html(
        '<section class="tq-notice-summary" aria-label="알림 요약">'
        '<div class="tq-notice-summary-copy">'
        '<span class="tq-notice-kicker">TRADEQUEST NOTIFICATION CENTER</span>'
        '<h3>놓치지 말아야 할 회사 소식</h3>'
        '<p>거래 제안, 계약 결과, 거래처 관계와 회사 성장 소식을 한곳에서 확인하세요.</p>'
        '</div>'
        '<div class="tq-notice-summary-metrics">'
        f'<div><small>전체 알림</small><strong>{total:,}<em>건</em></strong></div>'
        f'<div class="is-unread"><small>읽지 않음</small><strong>{unread:,}<em>건</em></strong></div>'
        f'<div><small>읽음</small><strong>{read:,}<em>건</em></strong></div>'
        '</div></section>'
    )


def render() -> None:
    page_header("알림 센터", "거래 결과와 회사 성장, 거래처 관계의 주요 소식을 확인하세요.")

    all_items = repo.get_notifications(200)
    unread = sum(1 for item in all_items if not item["is_read"])
    read = len(all_items) - unread
    _summary(len(all_items), unread, read)

    mode = st.session_state.get("notification_filter", "전체")
    if mode not in FILTERS:
        mode = "전체"
        st.session_state["notification_filter"] = mode

    with st.container(key="notification_toolbar"):
        f1, f2, f3, action = st.columns([1, 1, 1, 1.55], gap="medium")
        for col, value, count in (
            (f1, "전체", len(all_items)),
            (f2, "읽지 않음", unread),
            (f3, "읽음", read),
        ):
            with col:
                st.button(
                    f"{value}  {count:,}",
                    key=f"notification_filter_{value}",
                    type="primary" if mode == value else "secondary",
                    use_container_width=True,
                    on_click=_set_filter,
                    args=(value,),
                )
        with action:
            st.button(
                "모두 읽음으로 표시",
                key="notification_mark_all",
                type="secondary",
                use_container_width=True,
                disabled=unread == 0,
                on_click=_mark_all_read,
            )

    if mode == "읽지 않음":
        visible = [item for item in all_items if not item["is_read"]]
    elif mode == "읽음":
        visible = [item for item in all_items if item["is_read"]]
    else:
        visible = all_items

    st.markdown("### 최근 소식")
    st.caption(f"{len(visible):,}개의 알림이 표시되고 있습니다.")

    if not visible:
        html(
            '<section class="tq-notice-empty" aria-live="polite">'
            f'<div class="tq-notice-empty-art">{icons.tag("bell", 104)}</div>'
            '<h3>표시할 알림이 없습니다.</h3>'
            '<p>새로운 거래 제안, 정산 결과, 거래처 관계 변화와 회사 성장 소식이 생기면 이곳에 표시됩니다.</p>'
            '</section>'
        )
        return

    for item in visible:
        label, icon_name, css_key = CATEGORY.get(item["category"], ("안내", "info", "system"))
        is_unread = not bool(item["is_read"])
        status_label = "읽지 않음" if is_unread else "읽음"
        status_class = "unread" if is_unread else "read"
        title = html_lib.escape(str(item["title"]))
        message = html_lib.escape(str(item["message"]))
        with st.container(border=True, key=f"notice_card_{item['id']}"):
            html(
                f'<article class="tq-notice-item {status_class} {css_key}">'
                f'<div class="tq-notice-icon">{icons.tag(icon_name, 72)}</div>'
                '<div class="tq-notice-copy">'
                '<div class="tq-notice-meta">'
                f'<span class="tq-notice-category">{label}</span>'
                f'<span class="tq-notice-status {status_class}">{status_label}</span>'
                f'<time>{_date(item["created_at"])}</time>'
                '</div>'
                f'<h3>{title}</h3>'
                f'<p>{message}</p>'
                '</div></article>'
            )
            action1, action2 = st.columns([1.45, 1], gap="medium")
            with action1:
                st.button(
                    "관련 화면으로 이동",
                    key=f"notice_open_{item['id']}",
                    use_container_width=True,
                    type="primary" if is_unread else "secondary",
                    on_click=_open_target,
                    args=(item["id"], item["target_page"]),
                )
            with action2:
                st.button(
                    "읽음 처리" if is_unread else "읽음 완료",
                    key=f"notice_read_{item['id']}",
                    use_container_width=True,
                    disabled=not is_unread,
                    on_click=_mark_read,
                    args=(item["id"],),
                )
