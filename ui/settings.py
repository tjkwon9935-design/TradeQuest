"""게임 설정: 화면 옵션, 저장 데이터 백업·복원, 게임 초기화."""

import json
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

import streamlit as st

from database import repository as repo
from ui import icons
from ui.common import html

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(getattr(repo, "DB_PATH", ROOT / "data" / "tradequest_v6.db"))
BACKUP_DIR = ROOT / "data" / "backups"
PREFS_PATH = ROOT / "data" / "ui_settings.json"
DEFAULTS = {"large_text": False, "show_map": True}


def load_prefs():
    try:
        return {**DEFAULTS, **json.loads(PREFS_PATH.read_text(encoding="utf-8"))}
    except (OSError, ValueError, TypeError):
        return dict(DEFAULTS)


def _save_pref(name):
    prefs = {**load_prefs(), name: st.session_state[f"pref_{name}"]}
    PREFS_PATH.parent.mkdir(exist_ok=True)
    PREFS_PATH.write_text(json.dumps(prefs), encoding="utf-8")


def _copy(source, target):
    with closing(sqlite3.connect(source)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)


def backup():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"저장 파일을 찾을 수 없습니다: {DB_PATH}")
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    target = BACKUP_DIR / f"save_{datetime.now():%Y%m%d_%H%M%S_%f}.db"
    _copy(DB_PATH, target)
    return target


def reset_game(mode="hard"):
    """백업 후 새 세이브를 만들고 선택한 난이도를 저장한다."""
    saved = backup()
    try:
        with closing(sqlite3.connect(DB_PATH, isolation_level=None)) as db:
            tables = db.execute("SELECT name FROM sqlite_master WHERE type='table' "
                                "AND name NOT LIKE 'sqlite_%'").fetchall()
            db.execute("BEGIN")
            for (name,) in tables:
                db.execute(f'DROP TABLE "{name}"')
            db.execute("COMMIT")
        repo.init_db()
        repo.set_difficulty_mode(mode)
        repo.get_company()
    except Exception:
        _copy(saved, DB_PATH)
        raise


def restore(path):
    backup()  # 불러오기 직전 상태도 남긴다
    _copy(path, DB_PATH)


def _run(action, done, *action_args):
    """버튼 콜백: 실행하고, 이전 게임의 화면 상태를 비운다."""
    try:
        action(*action_args)
    except Exception as error:
        st.session_state["flash"] = ("error", f"처리하지 못했습니다: {error}")
        return
    st.session_state.clear()
    st.session_state["_tq_entered_game"] = True
    st.session_state["nav"] = "설정"
    st.session_state["flash"] = ("success", done)


def _backup_now():
    try:
        st.session_state["flash"] = ("success", f"백업했습니다: {backup().name}")
    except Exception as error:
        st.session_state["flash"] = ("error", f"백업하지 못했습니다: {error}")


def _heading(icon, title):
    html(f'<div class="tq-head">{icons.tag(icon, 96)}<h3>{title}</h3></div>')


def render():
    if st.button("← 타이틀 화면으로 돌아가기", key="return_to_title"):
        st.session_state.pop("_tq_entered_game", None)
        st.session_state.pop("nav", None)
        st.session_state.pop("_tq_title_view", None)
        st.rerun()
    _panels()


def _panels():
    st.markdown("## 게임 설정")
    if "flash" in st.session_state:
        kind, message = st.session_state.pop("flash")
        getattr(st, kind)(message)
    prefs = load_prefs()
    left, middle, right = st.columns(3)
    with left.container(border=True, key="card_screen"):
        _heading("map_toggle", "화면")
        for name, label in [("large_text", "큰 글씨"), ("show_map", "홈에서 무역 지도 보기")]:
            st.toggle(label, value=prefs[name], key=f"pref_{name}",
                      on_change=_save_pref, args=(name,))
    with middle.container(border=True, key="card_save"):
        _heading("backup", "저장 데이터")
        st.caption("게임 진행은 자동 저장됩니다. 중요한 시점은 따로 백업해 두세요.")
        st.button("지금 백업하기", on_click=_backup_now)
        files = sorted(BACKUP_DIR.glob("save_*.db"), reverse=True)
        if files:
            chosen = st.selectbox("불러올 백업 (최신순)", files, format_func=lambda p: p.stem)
            agree = st.checkbox("현재 진행 상황을 이 백업으로 바꿉니다", key="agree_restore")
            st.button("백업 불러오기", disabled=not agree, on_click=_run,
                      args=(lambda: restore(chosen), "백업을 불러왔습니다."))
    with right.container(border=True, key="card_reset"):
        _heading("reset", "새 게임 시작")
        st.write("새 게임을 시작하면 현재 진행 상황을 자동 백업하고, 선택한 난이도로 새 회사를 만듭니다.")
        current_mode = repo.get_company().get("difficulty_mode", "hard")
        selected_mode = st.radio(
            "새 게임 난이도", options=("easy", "hard"), index=0 if current_mode == "easy" else 1,
            horizontal=False,
            format_func=lambda value: "이지 모드 · 기존 장기 운영 설정" if value == "easy" else "하드 모드 · 20시간 도전 설정",
            key="new_game_difficulty",
        )
        agree = st.checkbox("현재 회사 데이터를 백업하고 새 게임을 시작하겠습니다", key="agree_reset")
        mode_label = "이지 모드" if selected_mode == "easy" else "하드 모드"
        st.button("선택한 난이도로 새 게임 시작", type="primary", disabled=not agree, on_click=_run,
                  args=(reset_game, f"{mode_label} 새 게임을 시작했습니다.", selected_mode))
    with left.container(border=True, key="card_info"):
        _heading("info", "게임 정보")
        company = repo.get_company()
        current_mode = company.get("difficulty_mode", "pending")
        mode_label = {"easy": "이지 모드", "hard": "하드 모드"}.get(current_mode, "미선택")
        st.write(f"현재 세이브 난이도: **{mode_label}**")
        if current_mode == "pending":
            st.write("새 회사를 시작할 때 난이도를 선택할 수 있습니다.")
        else:
            st.write("난이도는 새 게임 데이터를 만들 때 선택하며, 앱을 다시 실행해도 현재 세이브에 저장된 설정을 유지합니다.")
        st.caption("TradeQuest v6 프로토타입. 가격, 비용, 확률, 일정은 게임용 가상 값입니다.")
