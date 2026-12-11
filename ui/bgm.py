"""Persistent BGM component for the title screen and gameplay HUD.

It is rendered once per active view: fixed in the title screen, and inline in the
game HUD immediately after the notification bell. During gameplay the HUD has a
stable structure across reruns, so its keyed iframe is not recreated on page changes.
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


def render(placement: str = "title") -> None:
    """Render the one keyed BGM player. Gameplay mounts it beside the bell in the HUD."""
    if placement == "hud":
        placement_css = """
        .st-key-tradequest_home_bgm_player {
          position: relative !important;
          inset: auto !important;
          width: 100% !important;
          max-width: 100% !important;
          height: 82px !important;
          min-height: 82px !important;
          margin: 0 !important;
          padding: 0 !important;
          overflow: visible !important;
          display: block !important;
          visibility: visible !important;
          opacity: 1 !important;
          pointer-events: auto !important;
          z-index: 30 !important;
        }
        """
    else:
        # On the title screen there is no notification HUD, so keep the toggle in
        # the open upper-right area of the supplied key art.
        placement_css = """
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
        f"<style>{placement_css}\n"
        ".st-key-tradequest_home_bgm_player{overflow:visible!important;min-height:82px!important;pointer-events:auto!important}\n"
        ".st-key-tradequest_home_bgm_player iframe{display:block!important;visibility:visible!important;width:100%!important;height:82px!important;min-height:82px!important;border:0;background:transparent;pointer-events:auto!important;overflow:visible!important}\n"
        "</style>",
        unsafe_allow_html=True,
    )
    _bgm_player(key="tradequest_home_bgm_player", default=None)
