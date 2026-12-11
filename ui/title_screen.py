"""TradeQuest 타이틀 화면. 사용자 제작 키아트를 배경으로 사용한다."""
from pathlib import Path
import base64

import streamlit as st

from database import repository as repo
from ui import bgm, settings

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
          padding: .55rem .8rem .8rem !important;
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
          border: 1px solid rgba(255,255,255,.18);
          border-radius: 12px;
          background: #123A58;
          box-shadow: 0 22px 58px rgba(0,0,0,.35);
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
        .st-key-tq-title-menu {
          position: absolute !important;
          z-index: 20 !important;
          left: 2.3% !important;
          bottom: 3.1% !important;
          width: 292px !important;
          max-width: 34% !important;
          padding: .78rem .85rem .62rem !important;
          border: 2px solid rgba(255,200,87,.92) !important;
          border-radius: 17px !important;
          background: rgba(16,43,64,.93) !important;
          box-shadow: 0 12px 30px rgba(5,19,31,.36), inset 0 1px rgba(255,255,255,.09) !important;
          backdrop-filter: blur(4px);
          line-height: 1.35 !important;
        }
        .st-key-tq-title-menu [data-testid="stVerticalBlock"] { gap: .42rem !important; }
        .tq-title-menu-heading {
          margin: 0 0 .05rem;
          color: #F2FAFC;
          font-size: .76rem;
          font-weight: 900;
          letter-spacing: .15em;
        }
        .tq-title-menu-subtitle {
          margin: 0 0 .3rem;
          color: #C8DFE9;
          font-size: .73rem;
          line-height: 1.45;
        }
        .st-key-tq-title-menu .stButton button {
          min-height: 2.55rem !important;
          border-radius: 10px !important;
          font-weight: 850 !important;
          letter-spacing: .01em;
          transition: transform .12s ease, background .12s ease;
        }
        .st-key-tq-title-menu .stButton button:hover { transform: translateY(-1px); }
        .st-key-tq-title-menu .stButton button[kind="primary"] {
          background: #FFC857 !important;
          border: 1px solid #FFE5A5 !important;
          color: #1D4963 !important;
        }
        .st-key-tq-title-menu .stButton button[kind="secondary"] {
          background: rgba(242,250,252,.10) !important;
          border: 1px solid rgba(242,250,252,.25) !important;
          color: #F2FAFC !important;
        }
        .st-key-tq-title-menu [data-testid="stMarkdownContainer"] p,
        .st-key-tq-title-menu label,
        .st-key-tq-title-menu [data-testid="stCaptionContainer"] {
          color: #E1EFF4 !important;
        }
        .st-key-tq-title-menu [data-testid="stRadio"] > label,
        .st-key-tq-title-menu [data-testid="stCheckbox"] label { color: #F2FAFC !important; }
        .st-key-tq-title-menu [data-testid="stRadio"] div[role="radiogroup"] { gap: .28rem; }
        .st-key-tq-title-menu .tq-title-mode-note {
          padding: .55rem .65rem;
          margin: .1rem 0 .2rem;
          border-radius: 9px;
          border: 1px solid rgba(242,250,252,.14);
          background: rgba(242,250,252,.09);
          color: #DCECF2;
          font-size: .75rem;
          line-height: 1.45;
        }
        .st-key-tq-title-menu .tq-title-mode-note b { color: #FFC857; }
        .st-key-tq-title-menu iframe { display:block; margin: .1rem auto 0; }
        .tq-title-footer {
          margin: .1rem 0 0;
          color: #B7D1DD;
          font-size: .62rem;
          text-align: center;
          letter-spacing: .08em;
        }
        @media (max-width: 900px) {
          [data-testid="stMainBlockContainer"] { padding: .4rem .45rem .6rem !important; }
          .st-key-tq-title-menu { width: 270px !important; max-width: 39% !important; left: 1.8% !important; bottom: 2.5% !important; }
          .st-key-tq-title-menu .stButton button { min-height: 2.3rem !important; }
        }
        @media (max-width: 680px) {
          .st-key-tq-title-menu {
            position: relative !important;
            left: auto !important; bottom: auto !important;
            width: 100% !important; max-width: 100% !important;
            margin-top: .55rem !important;
          }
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
                st.markdown('<div class="tq-title-menu-heading">NEW VOYAGE</div>', unsafe_allow_html=True)
                st.markdown('<div class="tq-title-menu-subtitle">새로운 무역회사를 설립하고 첫 항해를 시작하세요.</div>', unsafe_allow_html=True)
                selected = st.radio(
                    "운영 난이도 선택",
                    options=("easy", "hard"),
                    format_func=lambda value: "🌱 이지 모드 · 편안한 성장" if value == "easy" else "🔥 하드 모드 · 20시간 도전",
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
                bgm.render()
            else:
                st.markdown('<div class="tq-title-menu-heading">SET SAIL</div>', unsafe_allow_html=True)
                st.markdown('<div class="tq-title-menu-subtitle">다음 목적지를 선택하세요.</div>', unsafe_allow_html=True)
                if st.button("▶  이어하기", key="tq_title_continue", type="primary", use_container_width=True, disabled=not can_continue):
                    _enter_game("홈")
                if not can_continue:
                    st.caption("이어갈 회사가 없습니다. 새 게임을 시작해 주세요.")
                if st.button("✦  새 게임", key="tq_title_new_game", use_container_width=True):
                    st.session_state["_tq_title_view"] = "new_game"
                    st.rerun()
                if st.button("⚙  설정", key="tq_title_settings", use_container_width=True):
                    _enter_game("설정")
                bgm.render()
                st.markdown('<div class="tq-title-footer">TRADEQUEST v6 · SINGLE PLAYER BUSINESS SIMULATION</div>', unsafe_allow_html=True)
