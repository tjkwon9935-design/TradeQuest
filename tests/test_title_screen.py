from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_app_routes_to_title_screen_before_rendering_game_hub():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert 'if not st.session_state.get("_tq_entered_game", False):' in source
    assert "render_title_screen(company)" in source
    assert "st.stop()" in source
    assert "hub.render_hud" in source


def test_user_title_art_is_used_instead_of_previous_map_card_layout():
    source = (ROOT / "ui" / "title_screen.py").read_text(encoding="utf-8")
    image = ROOT / "assets" / "title" / "title_background.png"
    assert image.is_file()
    assert "TITLE_BACKGROUND" in source
    assert "tq-title-art" in source
    assert "TradeQuest 항구와 무역선 타이틀 화면" in source
    assert "map_scene.render" not in source


def test_title_menu_keeps_continue_option_while_bgm_mounts_globally():
    source = (ROOT / "ui" / "title_screen.py").read_text(encoding="utf-8")
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "bgm.render()" not in source
    assert 'bgm.render(placement="title")' in app
    assert 'key="tq_title_continue"' in source
    assert 'key="tq_title_new_game"' in source
    assert 'key="tq_title_settings"' in source
    assert 'can_continue = mode in {"easy", "hard"}' in source
    assert (ROOT / "assets" / "bgm" / "home_bgm.mp3").is_file()


def test_new_game_selects_mode_and_requires_backup_confirmation():
    source = (ROOT / "ui" / "title_screen.py").read_text(encoding="utf-8")
    assert 'options=("easy", "hard")' in source
    assert "settings.reset_game(mode)" in source
    assert 'key="tq_title_confirm_new_game"' in source
    assert "disabled=not confirm" in source
    assert 'st.session_state["_tq_entered_game"] = True' in source


def test_settings_can_return_to_title_without_clearing_saved_game():
    source = (ROOT / "ui" / "settings.py").read_text(encoding="utf-8")
    assert 'key="return_to_title"' in source
    assert 'st.session_state.pop("_tq_entered_game", None)' in source
    assert 'st.session_state["_tq_entered_game"] = True' in source


def test_title_art_is_full_hd_16_by_9_png():
    import struct
    image = ROOT / "assets" / "title" / "title_background.png"
    with image.open("rb") as file:
        header = file.read(24)
    assert header[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", header[16:24])
    assert (width, height) == (1280, 720)


def test_title_menu_has_roomy_desktop_controls_and_responsive_layout():
    source = (ROOT / "ui" / "title_screen.py").read_text(encoding="utf-8")
    assert "width: 440px !important" in source
    assert "padding: 1.95rem 1.5rem 1.28rem !important" in source
    assert "font-size: .98rem !important" in source
    assert "min-height: 3.85rem !important" in source
    assert "background: rgba(25,65,89,.98) !important" in source
    assert "NEW VOYAGE" in source and "SET SAIL" in source
    assert '"🌱 이지 모드" if value == "easy" else "🔥 하드 모드"' in source
    assert "overflow-wrap: anywhere !important" in source
    assert "@media (max-width: 680px)" in source
    assert "기존 회사를 이어가거나 새 회사를 설립하세요." in source


def test_title_bgm_control_is_larger_for_the_roomy_menu():
    source = (ROOT / "assets" / "bgm" / "index.html").read_text(encoding="utf-8")
    assert "max-width: 190px; min-width: 0; height: 62px" in source
    assert "height: 82}, \"*\"" in source
