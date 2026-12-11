"""Static checks for the local home-screen background music control."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BGM_DIR = ROOT / "assets" / "bgm"


def test_home_bgm_mp3_is_packaged():
    audio = BGM_DIR / "home_bgm.mp3"
    assert audio.is_file()
    assert audio.stat().st_size > 500_000
    header = audio.read_bytes()[:3]
    assert header == b"ID3" or header[0] == 0xFF


def test_player_has_direct_user_gesture_on_off_and_loop_controls():
    html = (BGM_DIR / "index.html").read_text(encoding="utf-8")
    assert '<audio id="bgm"' in html
    assert "loop" in html
    assert "audio.play()" in html
    assert "audio.pause()" in html
    assert 'button.addEventListener("click"' in html
    assert "volume = 0.28" in html


def test_player_preserves_state_and_position_in_tab_session():
    html = (BGM_DIR / "index.html").read_text(encoding="utf-8")
    assert "sessionStorage" in html
    assert "tradequest_home_bgm_enabled_v1" in html
    assert "tradequest_home_bgm_time_v1" in html


def test_bgm_is_mounted_once_at_a_stable_app_root_location():
    bgm_source = (ROOT / "ui" / "bgm.py").read_text(encoding="utf-8")
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    hub = (ROOT / "ui" / "hub.py").read_text(encoding="utf-8")
    title = (ROOT / "ui" / "title_screen.py").read_text(encoding="utf-8")

    assert "declare_component" in bgm_source
    assert 'key="tradequest_home_bgm_player"' in bgm_source
    assert 'bgm.render(playing_game=bool(st.session_state.get("_tq_entered_game", False)))' in app
    assert app.index("bgm.render(") < app.index('if not st.session_state.get("_tq_entered_game", False):')
    assert "bgm.render(" not in hub
    assert "bgm.render(" not in title
    assert "st.empty()  # Global BGM component is mounted once" in hub


def test_bgm_saves_playback_position_on_pause_and_page_lifecycle():
    html = (BGM_DIR / "index.html").read_text(encoding="utf-8")
    assert 'audio.addEventListener("pause", saveTime)' in html
    assert 'window.addEventListener("pagehide", saveTime)' in html
    assert 'document.addEventListener("visibilitychange"' in html
