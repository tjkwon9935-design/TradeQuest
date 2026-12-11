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
          width: 158px !important;
          height: 86px !important;
          min-height: 86px !important;
          overflow: visible !important;
          margin: 0 !important;
          padding: 0 !important;
        }
        """
    else:
        # The title menu occupies the lower-left corner of the key art.
        # Keep the BGM toggle visible in the open upper-right sky area instead
        # of placing it underneath the menu panel.
        placement = """
        .st-key-tradequest_home_bgm_player {
          position: fixed !important;
          z-index: 10020 !important;
          top: 18px !important;
          right: 24px !important;
          left: auto !important;
          bottom: auto !important;
          width: 190px !important;
          height: 86px !important;
          min-height: 86px !important;
          overflow: visible !important;
          margin: 0 !important;
          padding: 0 !important;
          display: block !important;
          visibility: visible !important;
          opacity: 1 !important;
          pointer-events: auto !important;
        }
        """
    st.markdown(
        f"<style>{placement}\n"
        ".st-key-tradequest_home_bgm_player{overflow:visible!important;min-height:86px!important}\n"
        ".st-key-tradequest_home_bgm_player iframe{display:block!important;visibility:visible!important;width:100%!important;height:86px!important;min-height:86px!important;border:0;background:transparent;pointer-events:auto;overflow:visible!important}\n"
        "@media(max-width:900px){.st-key-tradequest_home_bgm_player{left:auto!important;right:12px!important;top:12px!important;bottom:auto!important;width:158px!important;height:86px!important;min-height:86px!important}}\n"
        "</style>",
        unsafe_allow_html=True,
    )
    _bgm_player(key="tradequest_home_bgm_player", default=None)
