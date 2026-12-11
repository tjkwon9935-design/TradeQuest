"""Integrity checks for the home screen animation assets."""
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "animations"


def png_info(path):
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", data[16:24])
    color_type = data[25]
    return width, height, color_type


def test_all_home_animation_assets_exist_and_are_nonempty():
    for name in (
        "cargo_ship_idle.gif", "cargo_ship_idle_sheet.png", "cargo_ship_still.png",
        "ocean_wave.gif", "ocean_wave_sheet.png", "ocean_wave_still.png",
        "trade_assistant_idle.gif", "trade_assistant_idle_sheet.png", "trade_assistant_still.png",
    ):
        path = ASSETS / name
        assert path.is_file(), f"missing home animation asset: {name}"
        assert path.stat().st_size > 100, f"empty home animation asset: {name}"


def test_sprite_sheets_have_eight_horizontal_rgba_frames():
    expected = {
        "cargo_ship_idle_sheet.png": (2032, 127, 6),
        "ocean_wave_sheet.png": (736, 46, 6),
        "trade_assistant_idle_sheet.png": (368, 91, 6),
    }
    for name, info in expected.items():
        assert png_info(ASSETS / name) == info, name
        width, height, _ = info
        assert width // 8 > 0 and width % 8 == 0 and height > 0


def test_animated_gifs_have_valid_headers():
    for name in ("cargo_ship_idle.gif", "ocean_wave.gif", "trade_assistant_idle.gif"):
        data = (ASSETS / name).read_bytes()
        assert data[:6] in (b"GIF87a", b"GIF89a"), name
        assert struct.unpack("<HH", data[6:10])[0] > 0, name
        assert struct.unpack("<HH", data[6:10])[1] > 0, name
