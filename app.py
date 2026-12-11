"""TradeQuest v6 entry point. Run with: streamlit run app.py"""

import streamlit as st

from database import repository as repo
from ui import bgm

st.set_page_config(page_title="TradeQuest v6", page_icon="🌏", layout="wide",
                   initial_sidebar_state="collapsed")

# 타이틀 화면은 앱 세션에 진입할 때 표시한다. 이어하기·새 게임 선택 뒤에만 게임 허브를 연다.
repo.init_db()
company = repo.get_company()

# Keep the audio iframe mounted at the same root location on every Streamlit rerun.
# Page-specific BGM renders are intentionally avoided to prevent the player from
# being destroyed/recreated when switching between title screen and game pages.
bgm.render(playing_game=bool(st.session_state.get("_tq_entered_game", False)))
if not st.session_state.get("_tq_entered_game", False):
    from ui.title_screen import render as render_title_screen
    render_title_screen(company)
    st.stop()

# Apply the save-specific rules before importing UI modules that read game constants.
from core.difficulty import apply_mode
apply_mode(company.get("difficulty_mode", "hard"))

from ui import buyers, dashboard, deal, guide, history, hub, market, notifications, notify, settings
from ui.common import load_css

load_css()
hub.load_style()

active_contract = repo.load_active_contract()
page = st.session_state.get("nav", "홈")

# 거래 중에는 새 거래 선택과 업그레이드를 막는다. 메뉴 표시도 실제 화면과 맞춘다.
blocked = bool(active_contract) and page in ("시장 탐색", "회사 현황")
if blocked:
    page = "진행 중 거래"
    st.session_state["nav"] = page


def latest_result():
    result = st.session_state.get("last_result")
    if result is None:
        settled = [item for item in repo.get_history(1000) if item["status"] == "settled"]
        result = settled[0]["state"] if settled else None
    return result


hud = st.empty()
hub.render_hud(hud, repo.get_company(), active_contract)
hub.render_nav(page)
notify.show_pending()
if "toast" in st.session_state:
    st.toast(st.session_state.pop("toast"))

if blocked:
    st.warning("진행 중인 거래가 있습니다. 거래를 완료한 뒤 이용할 수 있습니다.")

if page == "홈":
    hub.render_home(active_contract, latest_result())
elif page == "시장 탐색":
    market.render()
elif page == "진행 중 거래":
    if active_contract:
        deal.render_active(active_contract)
    elif st.session_state.get("last_result"):
        deal.render_result(st.session_state["last_result"])
    else:
        st.info("현재 진행 중인 거래가 없습니다. 시장에서 새로운 거래 기회를 찾아보세요.")
        st.button("시장 탐색으로 이동", type="primary", on_click=hub.go, args=("시장 탐색",))
elif page == "거래 결과":
    result = latest_result()
    if result:
        deal.render_result(result)
    else:
        st.info("아직 확인할 거래 결과가 없습니다.")
elif page == "회사 현황":
    dashboard.render()
elif page == "거래처 보기":
    buyers.render()
elif page == "거래 기록":
    history.render()
elif page == "알림":
    notifications.render()
elif page == "무역 가이드":
    guide.render()
elif page == "설정":
    settings.render()
