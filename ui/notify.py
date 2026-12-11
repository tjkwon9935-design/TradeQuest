"""달성 축하 창. 확인한 항목은 다시 표시하지 않는다."""

import base64
from pathlib import Path

import streamlit as st

from database import repository as repo
from ui.common import html

ILLUSTRATION = Path(__file__).resolve().parent.parent / "assets" / "hub" / "achievement.svg"


def _achievement_art() -> str:
    """픽셀 아이콘 대신 게임의 컬러 벡터 일러스트를 크게 표시한다."""
    data = base64.b64encode(ILLUSTRATION.read_bytes()).decode("ascii")
    src = f"data:image/svg+xml;base64,{data}"
    return (
        '<div class="tq-achievement-art">'
        f'<img src="{src}" alt="무역회사의 성장을 축하하는 배와 트로피 일러스트">'
        '</div>'
    )


@st.dialog("🎉 축하합니다!")
def _dialog(keys, messages):
    st.balloons()
    html(_achievement_art())
    for message in messages:
        st.markdown(f"### {message}")
    if st.button("확인", type="primary", use_container_width=True):
        repo.mark_achievements_seen(keys)
        st.rerun()


def show_pending():
    keys, messages = repo.get_new_achievements()
    if keys:
        _dialog(keys, messages)
