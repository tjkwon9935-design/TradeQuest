"""Shared UI helpers."""

from pathlib import Path
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]


def load_css() -> None:
    css_path = ROOT / "assets" / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def html(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


def page_header(title: str, subtitle: str) -> None:
    """제목과 설명을 한 줄에 두어 세로 공간을 아낀다."""
    html(f'<div class="tq-head"><h2>{title}</h2><small>{subtitle}</small></div>')


def money(value: int | float) -> str:
    value = int(value)
    return f"-₩{-value:,}" if value < 0 else f"₩{value:,}"


def badge(text: str, tone: str = "") -> str:
    return f'<span class="tq-badge {tone}">{text}</span>'


def stats(*items: tuple) -> None:
    """(이름, 값) 또는 (이름, 값, 'good'|'bad') 타일 한 줄."""
    cells = "".join(
        f'<div class="{item[2] if len(item) > 2 else ""}"><small>{item[0]}</small><b>{item[1]}</b></div>'
        for item in items
    )
    html(f'<div class="tq-stats">{cells}</div>')


def rows(*items: tuple, total: tuple | None = None) -> None:
    """이름-값 목록. 선택지끼리 같은 줄 위치에서 비교할 수 있게 한다."""
    body = "".join(
        f'<div><span>{item[0]}</span><b class="{item[2] if len(item) > 2 else ""}">{item[1]}</b></div>'
        for item in items
    )
    if total:
        body += (f'<div class="total"><span>{total[0]}</span>'
                 f'<b class="{total[2] if len(total) > 2 else ""}">{total[1]}</b></div>')
    html(f'<div class="tq-rows">{body}</div>')
