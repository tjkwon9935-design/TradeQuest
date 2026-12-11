"""게임 허브 화면: 상단 HUD, 홈, 하단 메뉴. 게임 규칙과 저장 로직은 건드리지 않는다."""

import base64
from functools import lru_cache
from html import escape
from pathlib import Path

import streamlit as st

from database import repository as repo
from ui import bgm, growth_view, icons, map_scene, settings
from ui.common import html, money

ASSETS = Path(__file__).resolve().parent.parent / "assets" / "hub"
ANIMATION_ASSETS = Path(__file__).resolve().parent.parent / "assets" / "animations"

# (내부 페이지 키, 화면에 보이는 이름, 아이콘). 키는 기존 코드의 이름을 그대로 쓴다.
MENU = [
    ("홈", "홈", "home"),
    ("시장 탐색", "시장 탐색", "market"),
    ("진행 중 거래", "거래 진행", "deal"),
    ("거래 결과", "거래 결과", "result"),
    ("회사 현황", "회사 성장", "growth"),
    ("거래처 보기", "거래처 보기", "buyers"),
    ("거래 기록", "거래 기록", "history"),
    ("무역 가이드", "무역 가이드", "guide"),
    ("설정", "설정", "settings"),  # 항상 맨 오른쪽
]


def _uri(name):
    data = base64.b64encode((ASSETS / f"{name}.svg").read_bytes()).decode()
    return f"data:image/svg+xml;base64,{data}"


@lru_cache(maxsize=16)
def _animation_uri(name):
    """Return a small local animation asset as a data URI for self-contained HTML."""
    path = ANIMATION_ASSETS / name
    if not path.is_file():
        return ""
    mime = "image/gif" if path.suffix.lower() == ".gif" else "image/png"
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def _picture(gif_name, still_name, css_class, alt):
    """Animated image with a first-frame fallback for reduced-motion preferences."""
    gif_uri = _animation_uri(gif_name)
    still_uri = _animation_uri(still_name)
    if not gif_uri:
        return ""
    source = f'<source media="(prefers-reduced-motion: reduce)" srcset="{still_uri}">' if still_uri else ""
    return (f'<picture class="{css_class}">{source}'
            f'<img src="{gif_uri}" alt="{escape(alt)}" loading="eager"></picture>')


def _home_animation_state(active, last_result):
    """Map persisted trade progress to a stable ship position and assistant line."""
    if active:
        step = active.get("step", "supplier")
        if step == "supplier":
            return ("preparing", 45, 72, "거래 준비 중", "새 거래가 시작됐어요!", "먼저 상품을 공급할 업체를 골라볼까요?")
        if step == "shipping":
            return ("departing", 50, 74, "출항 준비", "공급업체를 정했어요!", "이제 어떤 운송 방법을 이용할지 결정해 주세요.")
        return ("sailing", 54, 71, "운송 중 · 돌발 상황 대응", "무역선이 항해 중이에요!", "배송 중 발생한 상황에 맞춰 대응을 선택해 주세요.")

    state = last_result if isinstance(last_result, dict) else {}
    result = state.get("result") if isinstance(state.get("result"), dict) else {}
    if state.get("status") == "settled" or result:
        late = int(result.get("days_late", 0) or 0)
        profit = int(result.get("profit", state.get("profit", 0)) or 0)
        if late:
            return ("arrived-late", 45, 72, "한국 항구 · 배송 결과 확인", "거래가 마무리됐어요.", f"이번 거래는 배송이 {late}일 늦었어요. 다음에는 운송 조건을 살펴봐요.")
        if profit < 0:
            return ("arrived", 45, 72, "한국 항구 · 손익 검토", "거래가 마무리됐어요.", "이번 거래는 아쉬운 결과였어요. 다음 기회에 만회해 봐요!")
        return ("arrived", 45, 72, "한국 항구 · 다음 거래 준비", "납품을 성공적으로 마쳤어요!", "좋은 성과예요. 다음 무역 기회도 찾아볼까요?")

    return ("idle", 45, 72, "한국 항구 · 대기 중", "안녕하세요!", "새로운 무역 기회를 찾아 일본 시장으로 떠나볼까요?")


MAP_PHASE = {"preparing": "ready", "departing": "ready", "sailing": "sail"}  # 나머지(idle·arrived)는 항구 대기


def _render_home_world(offers, active, last_result):
    """도트 무역 지도(파도·구름·무역선). 선박은 거래 진행 단계에서 위치가 정해진다."""
    state, _, _, label, _, _ = _home_animation_state(active, last_result)
    offer = (active or {}).get("offer") or {}
    destination = offer.get("buyer_id") or offer.get("source_offer_id") or offer.get("id")
    with st.container(key="home_world"):
        map_scene.render(offers, destination, MAP_PHASE.get(state, "idle"), label)


def _render_home_assistant(active, last_result):
    _, _, _, _, headline, message = _home_animation_state(active, last_result)
    character = _picture(
        "trade_assistant_idle.gif", "trade_assistant_still.png",
        "tq-home-assistant-art", "TradeQuest 무역회사 직원 안내 캐릭터",
    )
    html(
        '<div class="tq-home-assistant">'
        f'{character}'
        '<div class="tq-home-assistant-bubble">'
        '<small>TRADE ASSISTANT</small>'
        f'<strong>{escape(headline)}</strong>'
        f'<p>{escape(message)}</p>'
        '</div></div>'
    )


def go(page):
    """버튼의 on_click에서 호출해 화면을 바꾼다."""
    st.session_state["nav"] = page


def load_style():
    """아이콘처럼 파이썬에서 만들어야 하는 CSS만 둔다. 나머지는 assets/style.css."""
    css = "".join(
        f'.st-key-nav{i} button::before{{content:"";width:3rem;height:3rem;flex:none;'
        f'background:url("{icons.uri(icon)}") center/contain no-repeat;image-rendering:pixelated}}'
        for i, (_, _, icon) in enumerate(MENU)
    )
    unread = repo.get_unread_notification_count()
    badge_text = "9+" if unread > 9 else str(unread)
    badge_content = f'content:"{badge_text}";' if unread else 'content:"";'
    css += (
        f'.st-key-top_notification_bell button::before{{'
        f'background-image:url("{_uri("bell")}");}}'
        f'.st-key-top_notification_bell button::after{{{badge_content}'
        f'opacity:{1 if unread else 0};}}'
    )
    if settings.load_prefs()["large_text"]:
        css += "html{font-size:clamp(14.5px,min(1vw,2.05vh),24px)}"
    html(f"<style>{css}</style>")


def render_hud(slot, company, active):
    """상단 HUD. 알림은 게임명 옆의 원형 종 버튼으로 연다."""
    unread = repo.get_unread_notification_count()
    with slot.container(key="tq-hud-wrap"):
        # Reserve a generous, adjacent action area for the notification bell and BGM.
        # The brand is slightly narrower so neither control is pushed off-screen.
        brand_col, bell_col, bgm_col, month_col, cash_col, reputation_col, deals_col = st.columns(
            [2.55, 0.72, 1.12, 1.22, 1.52, 0.94, 1.55],
            gap="small",
            vertical_alignment="center",
        )
        with brand_col:
            mode = "이지" if company.get("difficulty_mode") == "easy" else "하드"
            mode_class = "easy" if company.get("difficulty_mode") == "easy" else "hard"
            html(f'<div class="tq-hud-brand">{icons.tag("logo", 56)}<strong>TradeQuest</strong>'
                 f'<span class="tq-hud-mode tq-hud-mode--{mode_class}">{mode}</span></div>')
        with bell_col:
            st.button(
                "알림",
                key="top_notification_bell",
                help=f"알림 열기 · 읽지 않은 알림 {unread}건",
                on_click=go,
                args=("알림",),
                type="secondary",
            )
        with bgm_col:
            # The keyed player is mounted in this same HUD slot on every gameplay rerun.
            # It therefore stays beside the bell and does not get recreated on page changes.
            bgm.render(placement="hud")
        with month_col:
            html(f'<div class="tq-hud-stat">{icons.tag("month", 34)}<span>경영</span><b>{company["current_month"]}개월 차</b></div>')
        with cash_col:
            html(f'<div class="tq-hud-stat">{icons.tag("cash", 34)}<span>자금</span><b>{money(company["cash"])}</b></div>')
        with reputation_col:
            html(f'<div class="tq-hud-stat">{icons.tag("reputation", 34)}<span>평판</span><b>{company["reputation"]}</b></div>')
        with deals_col:
            active_label = " · 1건 진행 중" if active else ""
            html(f'<div class="tq-hud-stat">{icons.tag("deals", 34)}<span>완료 거래</span><b>{company["completed_deals"]}건{active_label}</b></div>')




def render_nav(current):
    with st.container(key="hubnav"):
        for i, (page, label, _) in enumerate(MENU):
            st.button(label, key=f"nav{i}", on_click=go, args=(page,),
                      type="primary" if page == current else "secondary")


def _offer_preview(offers):
    # 재주문을 먼저 보여준다.
    for offer in sorted(offers, key=lambda o: -o["repeat_number"])[:3]:
        name = icons.PRODUCTS.get(offer["source_offer_id"])
        note = f"{offer['repeat_number']}차 재주문 · " if offer["repeat_number"] else ""
        html(f'<div class="tq-offer">{icons.tag(name, 64) if name else ""}<div><span class="tq-name">{offer["product"]}</span>'
             f'<small>{note}{money(offer["target_unit_price"])} / {offer["unit"]} · '
             f'기한 {offer["deadline_days"]}일 · 위험 {offer["risk_label"]}</small></div></div>')


def render_home(active, last_result=None):
    """World map and mission hub. Visual motion reflects the persisted trade state."""
    # Keep compatibility with older callers that passed only a boolean.
    if isinstance(last_result, bool):
        last_result = {"status": "settled"} if last_result else None

    show_map = settings.load_prefs()["show_map"]
    offers = repo.get_offers()
    world, mission = st.columns([7, 5]) if show_map else (None, st.container())
    if show_map:
        with world:
            _render_home_world(offers, active, last_result)
    with mission:
        with st.container(border=True, key="card_mission"):
            _render_home_assistant(active, last_result)
            if active:
                st.subheader("진행 중인 거래가 있어요")
                st.caption(f"{active['offer']['buyer']} · {active['offer']['product']}")
            else:
                st.subheader("일본에서 거래 기회를 찾아보세요")
                reorders = sum(1 for o in offers if o["repeat_number"])
                st.caption(f"열린 제안 {len(offers)}건" + (f" · 재주문 {reorders}건 도착" if reorders else ""))
                _offer_preview(offers)
            st.button("거래 이어하기" if active else "거래 시작하기", key="start", type="primary",
                      use_container_width=True, on_click=go,
                      args=("진행 중 거래" if active else "시장 탐색",))
    growth_view.home_summary()
