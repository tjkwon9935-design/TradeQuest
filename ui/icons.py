"""상품 도트 아이콘. assets/icons/의 PNG를 바꾸면 화면에 바로 반영된다."""

import base64
from pathlib import Path

import streamlit as st

ICONS = Path(__file__).resolve().parent.parent / "assets" / "icons"
PRODUCTS = {
    # Original products retain their existing artwork.
    "JP_YUZU_01": "tea",
    "JP_COSMETICS_01": "cosmetics",
    "JP_COMPONENTS_01": "chip",
    "JP_TOKYO_LIFE_01": "living",
    "JP_CHIBA_FOOD_01": "ramen",
    "JP_KOBE_DAILY_01": "stationery",
    "JP_SEAWEED_01": "seaweed",
    "JP_KIMCHI_01": "kimchi",
    "JP_MACHINE_01": "machine",
    # New products: use the clearest matching artwork from the supplied sheet.
    "JP_RAMEN_01": "product_yakgwa",
    "JP_FUKUOKA_PREMIUM_01": "product_jang_set",
    "JP_SAITAMA_BEAUTY_01": "product_suncare",
    "JP_SHIZUOKA_TECH_01": "product_sensor_module",
    "JP_LIVING_01": "product_tumbler",
    "JP_STATIONERY_01": "product_character_goods",
    "JP_TOKYO_GRAND_01": "product_eco_kitchen",
    "JP_OSAKA_PREMIUM_01": "product_scalp_care",
    "JP_NAGOYA_ADVANCED_01": "product_motor_control",
}


def uri(name):
    """아이콘 파일이 아직 없는 신규 바이어는 공통 거래처 아이콘으로 표시한다.

    외부 픽셀 아트 작업이 끝나면 assets/icons/buyer_*.png 파일을 추가하는 것만으로
    별도 코드 수정 없이 개별 엠블럼이 자동 적용된다.
    """
    path = ICONS / f"{name}.png"
    if not path.is_file():
        path = ICONS / "buyers.png"
    data = base64.b64encode(path.read_bytes()).decode()
    return f"data:image/png;base64,{data}"


def product(offer, size=96):
    name = PRODUCTS.get(offer.get("source_offer_id", offer["id"]))
    if name:
        st.markdown(f'<img alt="{offer["product"]}" src="{uri(name)}" width="{size}" height="{size}" '
                    'style="image-rendering:pixelated">', unsafe_allow_html=True)


def tag(name, size=48):
    return (f'<img alt="" src="{uri(name)}" style="width:{size / 16}rem;height:{size / 16}rem;'
            'image-rendering:pixelated">')


def show(name, size=48):
    st.markdown(tag(name, size), unsafe_allow_html=True)


def relation(score):
    floor = ((80, "partner"), (65, "good"), (55, "trust"), (40, "start"))
    return next((f"relation_{n}" for s, n in floor if score >= s), "relation_bad")


BUYER_ICONS = {
    "JP_YUZU_01": "buyer_tokyo",
    "JP_COSMETICS_01": "buyer_osaka",
    "JP_COMPONENTS_01": "buyer_nagoya",
    "JP_SEAWEED_01": "buyer_fukuoka",
    "JP_RAMEN_01": "buyer_sapporo",
    "JP_KIMCHI_01": "buyer_kyoto",
    "JP_LIVING_01": "buyer_yokohama",
    "JP_STATIONERY_01": "buyer_kobe",
    "JP_MACHINE_01": "buyer_sendai",
    "JP_TOKYO_LIFE_01": "buyer_tokyo_life",
    "JP_CHIBA_FOOD_01": "buyer_chiba",
    "JP_KOBE_DAILY_01": "buyer_kobe_daily",
    "JP_FUKUOKA_PREMIUM_01": "buyer_fukuoka_premium",
    "JP_SAITAMA_BEAUTY_01": "buyer_saitama",
    "JP_SHIZUOKA_TECH_01": "buyer_shizuoka",
    "JP_TOKYO_GRAND_01": "buyer_tokyo_grand",
    "JP_OSAKA_PREMIUM_01": "buyer_osaka_premium",
    "JP_NAGOYA_ADVANCED_01": "buyer_nagoya_advanced",
}

def buyer(buyer_id):
    """거래처 ID에 대응하는 픽셀 엠블럼 이름을 안전하게 반환한다."""
    return BUYER_ICONS.get(str(buyer_id), "buyers")
