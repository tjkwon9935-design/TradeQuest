"""Globally mounted home-screen BGM component.

The component must be rendered exactly once from app.py at a stable position.
Rendering it inside the title screen and HUD separately can unmount/recreate its
iframe during Streamlit reruns, causing the music to restart.
"""
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parent.parent
BGM_COMPONENT_DIR = ROOT / "assets" / "bgm"

_bgm_player = components.declare_component(
    "tradequest_home_bgm",
    path=str(BGM_COMPONENT_DIR),
)


def render(playing_game: bool = False) -> None:
    """Render the single persistent BGM iframe at a stable app-root location."""
    if playing_game:
        placement = """
        .st-key-tradequest_home_bgm_player {
          position: fixed !important;
          z-index: 10001 !important;
          top: 7px !important;
          left: 36.1vw !important;
          right: auto !important;
          bottom: auto !important;
          width: 126px !important;
          height: 60px !important;
          margin: 0 !important;
          padding: 0 !important;
        }
        """
    else:
        placement = """
        .st-key-tradequest_home_bgm_player {
          position: fixed !important;
          z-index: 10001 !important;
          left: calc(2.35vw + 18px) !important;
          right: auto !important;
          bottom: calc(3.05vh + 16px) !important;
          top: auto !important;
          width: 190px !important;
          height: 60px !important;
          margin: 0 !important;
          padding: 0 !important;
        }
        """
    st.markdown(
        f"<style>{placement}\n"
        ".st-key-tradequest_home_bgm_player iframe{display:block;width:100%;height:60px;border:0;background:transparent}\n"
        "@media(max-width:900px){.st-key-tradequest_home_bgm_player{left:auto!important;right:12px!important;bottom:12px!important;top:auto!important;width:150px!important;height:60px!important}}\n"
        "</style>",
        unsafe_allow_html=True,
    )
    _bgm_player(key="tradequest_home_bgm_player", default=None)
