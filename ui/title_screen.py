"""TradeQuest 타이틀 화면. 사용자 제작 키아트를 배경으로 사용한다."""
from pathlib import Path
import base64

import streamlit as st

from database import repository as repo
from ui import settings

ROOT = Path(__file__).resolve().parent.parent
TITLE_BACKGROUND = ROOT / "assets" / "title" / "title_background.png"


def _title_art_data() -> str:
    """타이틀 키아트를 브라우저에서 바로 표시할 수 있는 data URI로 반환한다."""
    if not TITLE_BACKGROUND.is_file():
        return ""
    encoded = base64.b64encode(TITLE_BACKGROUND.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _enter_game(page: str = "홈") -> None:
    st.session_state["_tq_entered_game"] = True
    st.session_state["nav"] = page
    st.session_state["_tq_title_view"] = "main"
    st.rerun()


def _start_new_game(mode: str) -> None:
    try:
        settings.reset_game(mode)
    except Exception as error:  # 사용자에게 백업/초기화 실패를 보여준다.
        st.error(f"새 회사를 만들지 못했습니다: {error}")
        return
    st.session_state.clear()
    st.session_state["_tq_entered_game"] = True
    st.session_state["nav"] = "홈"
    st.session_state["toast"] = f"{'이지' if mode == 'easy' else '하드'} 모드로 새 회사를 설립했습니다."
    st.rerun()


def _render_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
          --tq-navy: #1D4963;
          --tq-navy-deep: #143A51;
          --tq-sky: #3DA9DC;
          --tq-mint: #24B8A5;
          --tq-sun: #FFC857;
          --tq-ice: #F2FAFC;
        }
        html, body, [data-testid="stAppViewContainer"] {
          background: #102F48 !important;
        }
        header[data-testid="stHeader"] { height: 0 !important; background: transparent !important; }
        [data-testid="stToolbar"], [data-testid="stSidebar"], footer { display: none !important; }
        [data-testid="stMainBlockContainer"] {
          max-width: 1320px !important;
          padding: .65rem .9rem .9rem !important;
        }
        .st-key-tq-title-shell {
          position: relative !important;
          width: 100% !important;
          max-width: 1280px !important;
          margin: 0 auto !important;
          padding: 0 !important;
          overflow: visible !important;
          line-height: 0 !important;
        }
        .st-key-tq-title-shell [data-testid="stVerticalBlock"] { gap: 0 !important; }
        .tq-title-art {
          width: 100%;
          overflow: hidden;
          border: 1px solid rgba(255,255,255,.20);
          border-radius: 14px;
          background: #123A58;
          box-shadow: 0 24px 62px rgba(0,0,0,.38);
          line-height: 0;
        }
        .tq-title-art img {
          display: block;
          width: 100%;
          height: auto;
          aspect-ratio: 16 / 9;
          object-fit: contain;
          image-rendering: pixelated;
        }

        /* Main title menu: expanded top area and predictable text/button spacing. */
        .st-key-tq-title-menu {
          position: absolute !important;
          z-index: 20 !important;
          left: 2.35% !important;
          bottom: 3.05% !important;
          width: 440px !important;
          max-width: 43% !important;
          min-width: 0 !important;
          box-sizing: border-box !important;
          padding: 1.95rem 1.5rem 1.28rem !important;
          border: 2px solid rgba(255,200,87,.96) !important;
          border-radius: 21px !important;
          background: linear-gradient(155deg, rgba(16,48,72,.98), rgba(11,36,57,.97)) !important;
          box-shadow: 0 18px 42px rgba(5,19,31,.44), inset 0 1px rgba(255,255,255,.12) !important;
          backdrop-filter: blur(7px);
          line-height: 1.5 !important;
          overflow: visible !important;
        }
        .st-key-tq-title-menu [data-testid="stVerticalBlock"] {
          gap: .78rem !important;
          min-width: 0 !important;
        }
        .st-key-tq-title-menu [data-testid="stMarkdownContainer"] {
          margin: 0 !important;
          padding: 0 !important;
          overflow: visible !important;
        }
        .tq-title-menu-intro {
          display: block;
          margin: 0 0 .15rem;
          padding: 0 0 .22rem;
        }
        .tq-title-menu-heading {
          display: block;
          margin: 0 0 .58rem;
          color: #FFC857;
          font-size: 1.12rem;
          font-weight: 950;
          letter-spacing: .17em;
          line-height: 1.4;
          overflow-wrap: anywhere;
        }
        .tq-title-menu-subtitle {
          display: block;
          margin: 0;
          color: #E0EDF3;
          font-size: .94rem;
          font-weight: 650;
          line-height: 1.65;
          min-height: 2.9em;
          word-break: keep-all;
          overflow-wrap: break-word;
        }
        .st-key-tq-title-menu .stButton {
          width: 100%;
          min-width: 0;
          margin: 0 !important;
        }
        .st-key-tq-title-menu .stButton button {
          box-sizing: border-box !important;
          width: 100% !important;
          min-width: 0 !important;
          min-height: 3.85rem !important;
          height: auto !important;
          padding: .85rem 1rem !important;
          border-radius: 13px !important;
          font-size: .98rem !important;
          font-weight: 900 !important;
          letter-spacing: 0 !important;
          line-height: 1.35 !important;
          white-space: normal !important;
          overflow-wrap: anywhere !important;
          transition: transform .12s ease, background .12s ease, box-shadow .12s ease;
        }
        .st-key-tq-title-menu .stButton button p {
          margin: 0 !important;
          padding: 0 !important;
          font-size: .98rem !important;
          line-height: 1.35 !important;
          white-space: normal !important;
          overflow-wrap: anywhere !important;
        }
        .st-key-tq-title-menu .stButton button:hover {
          transform: translateY(-2px);
          box-shadow: 0 7px 16px rgba(0,0,0,.18);
        }
        .st-key-tq-title-menu .stButton button[kind="secondary"]:hover {
          background: #285F7A !important;
        }
        .st-key-tq-title-menu .stButton button[kind="primary"] {
          background: linear-gradient(180deg, #FFD979, #FFC857) !important;
          border: 1.5px solid #FFE8B0 !important;
          color: #183F57 !important;
          box-shadow: 0 5px 14px rgba(255,200,87,.18);
        }
        .st-key-tq-title-menu .stButton button[kind="secondary"] {
          background: rgba(25,65,89,.98) !important;
          border: 1.5px solid rgba(205,231,241,.68) !important;
          color: #F2FAFC !important;
        }
        .st-key-tq-title-menu [data-testid="stMarkdownContainer"] p,
        .st-key-tq-title-menu label,
        .st-key-tq-title-menu [data-testid="stCaptionContainer"] {
          color: #E6F2F6 !important;
          font-size: .88rem !important;
          line-height: 1.55 !important;
          overflow-wrap: anywhere !important;
        }
        .st-key-tq-title-menu [data-testid="stCaptionContainer"] {
          box-sizing: border-box !important;
          padding: .62rem .78rem !important;
          margin: .08rem 0 .12rem !important;
          border: 1px solid rgba(205,231,241,.30);
          border-radius: 10px;
          background: rgba(7,27,44,.94);
        }
        .st-key-tq-title-menu [data-testid="stRadio"] > label,
        .st-key-tq-title-menu [data-testid="stCheckbox"] label { color: #F2FAFC !important; }
        .st-key-tq-title-menu [data-testid="stRadio"] > label {
          font-size: .9rem !important;
          font-weight: 850 !important;
          line-height: 1.4 !important;
          margin: 0 0 .32rem !important;
        }
        .st-key-tq-title-menu [data-testid="stRadio"] div[role="radiogroup"] {
          display: flex !important;
          flex-direction: column !important;
          gap: .48rem !important;
          width: 100% !important;
        }
        .st-key-tq-title-menu [data-testid="stRadio"] div[role="radiogroup"] label {
          box-sizing: border-box !important;
          display: flex !important;
          align-items: center !important;
          width: 100% !important;
          min-width: 0 !important;
          min-height: 2.85rem !important;
          padding: .58rem .72rem !important;
          border: 1px solid rgba(242,250,252,.24);
          border-radius: 11px;
          background: rgba(242,250,252,.12);
          white-space: normal !important;
          overflow: visible !important;
        }
        .st-key-tq-title-menu [data-testid="stRadio"] div[role="radiogroup"] label p {
          margin: 0 !important;
          font-size: .84rem !important;
          line-height: 1.35 !important;
          font-weight: 750 !important;
          white-space: normal !important;
          overflow-wrap: anywhere !important;
        }
        .st-key-tq-title-menu [data-testid="stCheckbox"] label p {
          margin: 0 !important;
          font-size: .78rem !important;
          line-height: 1.4 !important;
          white-space: normal !important;
        }
        .st-key-tq-title-menu .tq-title-mode-note {
          box-sizing: border-box !important;
          width: 100% !important;
          padding: .82rem .9rem !important;
          margin: .08rem 0 .24rem !important;
          border-radius: 11px;
          border: 1px solid rgba(242,250,252,.22);
          background: rgba(242,250,252,.10);
          color: #E1EFF4;
          font-size: .84rem;
          line-height: 1.58;
          overflow-wrap: anywhere;
        }
        .st-key-tq-title-menu .tq-title-mode-note b { color: #FFC857; font-size: .9rem; }
        .st-key-tq-title-menu iframe { display:block; margin: .18rem auto 0; max-width: 100% !important; }
        .tq-title-footer {
          margin: .48rem 0 0;
          color: #C3D9E3;
          font-size: .64rem;
          font-weight: 750;
          text-align: center;
          letter-spacing: .075em;
          line-height: 1.5;
          overflow-wrap: anywhere;
        }
        @media (max-width: 1100px) {
          .st-key-tq-title-menu { width: 420px !important; max-width: 46% !important; }
        }
        @media (max-width: 900px) {
          [data-testid="stMainBlockContainer"] { padding: .5rem .65rem .8rem !important; }
          .st-key-tq-title-menu {
            width: 390px !important;
            max-width: 48% !important;
            left: 1.8% !important;
            bottom: 2.5% !important;
            padding: 1.65rem 1.15rem 1.05rem !important;
          }
          .st-key-tq-title-menu .stButton button { min-height: 3.45rem !important; font-size: .92rem !important; }
          .st-key-tq-title-menu .stButton button p { font-size: .92rem !important; }
        }
        @media (max-width: 680px) {
          html, body, [data-testid="stAppViewContainer"] { overflow-y: auto !important; }
          [data-testid="stMainBlockContainer"] { padding: .45rem .55rem 1rem !important; }
          .st-key-tq-title-menu {
            position: relative !important;
            left: auto !important;
            bottom: auto !important;
            width: 100% !important;
            max-width: 520px !important;
            margin: .8rem auto .7rem !important;
            padding: 1.8rem 1.15rem 1.2rem !important;
          }
          .st-key-tq-title-menu [data-testid="stVerticalBlock"] { gap: .72rem !important; }
          .st-key-tq-title-menu .tq-title-menu-heading { font-size: 1.08rem !important; margin-bottom: .52rem !important; }
          .st-key-tq-title-menu .tq-title-menu-subtitle { font-size: .88rem !important; min-height: 0 !important; }
          .st-key-tq-title-menu .stButton button { min-height: 3.45rem !important; font-size: .9rem !important; padding: .72rem .8rem !important; }
          .st-key-tq-title-menu .stButton button p { font-size: .9rem !important; }
          .st-key-tq-title-menu [data-testid="stRadio"] div[role="radiogroup"] label p { font-size: .8rem !important; }
          .st-key-tq-title-menu .tq-title-mode-note { font-size: .8rem !important; }
          .tq-title-footer { font-size: .58rem !important; letter-spacing: .04em !important; }
        }
        @media (prefers-reduced-motion: reduce) {
          .st-key-tq-title-menu .stButton button { transition: none !important; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render(company: dict) -> None:
    """사용자 제작 타이틀 키아트를 표시하고 이어하기·새 게임 메뉴를 제공한다."""
    _render_styles()
    mode = company.get("difficulty_mode", "pending")
    can_continue = mode in {"easy", "hard"}
    view = st.session_state.get("_tq_title_view", "main")
    art_data = _title_art_data()

    with st.container(key="tq-title-shell"):
        if art_data:
            st.markdown(
                '<div class="tq-title-art">'
                f'<img src="{art_data}" alt="TradeQuest 항구와 무역선 타이틀 화면">'
                '</div>',
                unsafe_allow_html=True,
            )
        else:
            st.error("타이틀 이미지 파일을 찾을 수 없습니다. assets/title/title_background.png를 확인해 주세요.")

        with st.container(key="tq-title-menu"):
            if view == "new_game":
                st.markdown(
                    '<div class="tq-title-menu-intro">'
                    '<div class="tq-title-menu-heading">NEW VOYAGE</div>'
                    '<div class="tq-title-menu-subtitle">새로운 무역회사를 설립하고 첫 항해를 시작하세요.</div>'
                    '</div>',
                    unsafe_allow_html=True,
                )
                selected = st.radio(
                    "운영 난이도 선택",
                    options=("easy", "hard"),
                    format_func=lambda value: "🌱 이지 모드" if value == "easy" else "🔥 하드 모드",
                    key="tq_title_new_game_mode",
                )
                if selected == "easy":
                    st.markdown('<div class="tq-title-mode-note"><b>이지 모드</b><br>거래와 회사 성장을 비교적 여유롭게 경험할 수 있습니다.</div>', unsafe_allow_html=True)
                else:
                    st.markdown('<div class="tq-title-mode-note"><b>하드 모드</b><br>가격 협상, 원가, 월 운영비와 장기 실적을 신중하게 관리해야 합니다.</div>', unsafe_allow_html=True)
                confirm = st.checkbox("현재 저장 데이터를 자동 백업한 뒤 새 회사를 만듭니다.", key="tq_title_confirm_new_game")
                c1, c2 = st.columns(2, gap="small")
                with c1:
                    if st.button("← 돌아가기", key="tq_title_back", use_container_width=True):
                        st.session_state["_tq_title_view"] = "main"
                        st.rerun()
                with c2:
                    if st.button("새 회사 시작", key="tq_title_start_new", type="primary", disabled=not confirm, use_container_width=True):
                        _start_new_game(selected)
            else:
                st.markdown(
                    '<div class="tq-title-menu-intro">'
                    '<div class="tq-title-menu-heading">SET SAIL</div>'
                    '<div class="tq-title-menu-subtitle">기존 회사를 이어가거나 새 회사를 설립하세요.</div>'
                    '</div>',
                    unsafe_allow_html=True,
                )
                if st.button("▶  이어하기", key="tq_title_continue", type="primary", use_container_width=True, disabled=not can_continue):
                    _enter_game("홈")
                if not can_continue:
                    st.caption("저장된 회사가 없습니다. 새 게임을 시작해 주세요.")
                if st.button("✦  새 게임", key="tq_title_new_game", use_container_width=True):
                    st.session_state["_tq_title_view"] = "new_game"
                    st.rerun()
                if st.button("⚙  설정", key="tq_title_settings", use_container_width=True):
                    _enter_game("설정")
                st.markdown('<div class="tq-title-footer">TRADEQUEST v6 · SINGLE PLAYER BUSINESS SIMULATION</div>', unsafe_allow_html=True)
