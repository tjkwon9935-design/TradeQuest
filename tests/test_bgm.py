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
    assert 'bgm.render(placement="title")' in app
    assert "bgm.render(placement=\"hud\")" in hub
    assert 'with bell_col:' in hub and 'with bgm_col:' in hub
    assert hub.index('with bell_col:') < hub.index('with bgm_col:')
    assert "st.empty()  # Global BGM component is mounted once" not in hub
    assert "bgm.render(" not in title


def test_bgm_saves_playback_position_on_pause_and_page_lifecycle():
    html = (BGM_DIR / "index.html").read_text(encoding="utf-8")
    assert 'audio.addEventListener("pause", saveTime)' in html
    assert 'window.addEventListener("pagehide", saveTime)' in html
    assert 'document.addEventListener("visibilitychange"' in html


def test_title_bgm_toggle_is_positioned_outside_the_lower_left_menu():
    source = (ROOT / "ui" / "bgm.py").read_text(encoding="utf-8")
    assert "top: 18px !important" in source
    assert "right: 24px !important" in source
    assert "z-index: 10020 !important" in source
    assert "visibility: visible !important" in source
    assert "bottom: calc(3.05vh + 16px)" not in source


def test_turning_bgm_off_always_shows_off_state():
    html = (BGM_DIR / "index.html").read_text(encoding="utf-8")
    assert 'paint("OFF");' in html
    assert 'paint(shouldResume ? "재생 복원 중…" : "OFF");' not in html


def test_bgm_iframe_is_inline_in_hud_next_to_notification_and_title_stays_fixed():
    bgm_source = (ROOT / "ui" / "bgm.py").read_text(encoding="utf-8")
    stylesheet = (ROOT / "assets" / "style.css").read_text(encoding="utf-8")
    hub = (ROOT / "ui" / "hub.py").read_text(encoding="utf-8")
    html = (BGM_DIR / "index.html").read_text(encoding="utf-8")
    assert 'with bell_col:' in hub and 'with bgm_col:' in hub
    assert hub.index('with bell_col:') < hub.index('with bgm_col:')
    assert 'position: relative !important' in bgm_source
    assert 'position: fixed !important' in bgm_source
    assert '.st-key-tq-hud-wrap .st-key-tradequest_home_bgm_player iframe' in stylesheet
    assert ".wrap { width: 100%; height: 82px;" in html
    assert "height: 62px;" in html
    assert 'height: 82}, "*"' in html


def test_hud_makes_room_for_bgm_by_shifting_notification_left():
    hub = (ROOT / "ui" / "hub.py").read_text(encoding="utf-8")
    stylesheet = (ROOT / "assets" / "style.css").read_text(encoding="utf-8")
    assert '[2.55, 0.72, 1.12, 1.22, 1.52, 0.94, 1.55]' in hub
    assert 'nth-child(2) { flex: 0 0 3.75rem' in stylesheet
    assert 'nth-child(3) { flex: 0 0 8.1rem' in stylesheet
