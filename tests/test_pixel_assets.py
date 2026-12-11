"""Regression tests for the supplied pixel-art sprite sheets."""
from pathlib import Path
import struct

from core.game_data import BONUS_OBJECTIVES, MARKET_TRENDS

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / "assets" / "icons"


EXPECTED_CUSTOM_ICONS = {
    # Nine newly added buyer emblems.
    "buyer_tokyo_life", "buyer_chiba", "buyer_kobe_daily",
    "buyer_fukuoka_premium", "buyer_saitama", "buyer_shizuoka",
    "buyer_tokyo_grand", "buyer_osaka_premium", "buyer_nagoya_advanced",
    # Six monthly market trends.
    "trend_food_season", "trend_beauty_competition", "trend_component_demand",
    "trend_lifestyle_promotion", "trend_buyer_caution", "trend_steady_market",
    # Five company policies.
    "policy_balanced", "policy_cost_saving", "policy_quality_first",
    "policy_delivery_first", "policy_customer_first",
    # Four bonus objectives.
    "bonus_on_time", "bonus_profit_goal", "bonus_quality_goal", "bonus_customer_goal",
    # Four monthly fixed costs.
    "cost_office_rent", "cost_office_operations", "cost_sales_salary", "cost_logistics_salary",
    # Two relationship indicators.
    "relationship_partner", "relationship_recovery",
}


def _png_header(path: Path):
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", data[16:24])
    color_type = data[25]
    return width, height, color_type


def test_all_custom_pixel_assets_are_valid_transparent_32px_pngs():
    for name in EXPECTED_CUSTOM_ICONS:
        path = ICONS / f"{name}.png"
        assert path.is_file(), f"missing icon: {name}"
        assert _png_header(path) == (32, 32, 6), f"invalid 32x32 RGBA PNG: {name}"


def test_all_nine_new_buyer_icons_exist():
    buyer_icons = {
        "buyer_tokyo_life", "buyer_chiba", "buyer_kobe_daily",
        "buyer_fukuoka_premium", "buyer_saitama", "buyer_shizuoka",
        "buyer_tokyo_grand", "buyer_osaka_premium", "buyer_nagoya_advanced",
    }
    for icon_name in buyer_icons:
        assert (ICONS / f"{icon_name}.png").is_file()


def test_market_trends_and_bonus_objectives_have_icon_assets():
    for item in MARKET_TRENDS + BONUS_OBJECTIVES:
        assert item.get("icon"), item["id"]
        assert (ICONS / f"{item['icon']}.png").is_file(), item["id"]


def test_all_nine_new_product_icons_are_valid_transparent_32px_pngs():
    product_icons = {
        "product_yakgwa", "product_jang_set", "product_suncare",
        "product_sensor_module", "product_tumbler", "product_character_goods",
        "product_eco_kitchen", "product_scalp_care", "product_motor_control",
    }
    for icon_name in product_icons:
        path = ICONS / f"{icon_name}.png"
        assert path.is_file(), f"missing product icon: {icon_name}"
        assert _png_header(path) == (32, 32, 6), f"invalid product PNG: {icon_name}"
        from PIL import Image
        with Image.open(path) as image:
            assert image.getchannel("A").getextrema()[0] == 0, f"background must be transparent: {icon_name}"


def test_all_18_trade_products_have_resolvable_icons():
    from core.game_data import OPPORTUNITIES
    from ui.icons import PRODUCTS
    for offer in OPPORTUNITIES:
        icon_name = PRODUCTS.get(offer["id"])
        assert icon_name, f"missing product mapping: {offer['id']}"
        assert (ICONS / f"{icon_name}.png").is_file(), f"missing mapped icon: {offer['id']} -> {icon_name}"
