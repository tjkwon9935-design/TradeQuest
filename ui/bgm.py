"""Persistent home-screen BGM control implemented as a small local component."""
from pathlib import Path

import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parent.parent
BGM_COMPONENT_DIR = ROOT / "assets" / "bgm"

# A keyed component keeps its browser-side audio element alive across Streamlit reruns
# and navigation. Playback starts only after the player clicks the BGM control.
_bgm_player = components.declare_component(
    "tradequest_home_bgm",
    path=str(BGM_COMPONENT_DIR),
)


def render() -> None:
    """Render the compact ON/OFF control in the global HUD."""
    _bgm_player(key="tradequest_home_bgm_player", default=None)
