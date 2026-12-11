"""Optional, beginner-friendly trade guide."""

import streamlit as st

from ui import icons
from ui.common import html, page_header

TOPICS = [
    ("deals", "1. 바이어와 거래 기회", "바이어는 상품을 구매하려는 해외 고객입니다. 바이어가 원하는 상품, 수량, 가격, 납품 기한을 확인하고 우리 회사가 거래할지 결정합니다."),
    ("profit", "2. 판매 가격과 이익", "판매 가격에서 상품 매입 비용, 운송비, 상황 대응 비용 등을 빼면 거래 이익이 됩니다. 가격을 낮추면 거래가 성사되기 쉬워질 수 있지만 남는 이익은 줄어듭니다."),
    ("ship_economy", "3. 공급업체와 운송", "공급업체는 우리 회사에 상품을 공급하는 파트너입니다. 운송은 상품을 고객에게 보내는 과정입니다. 저렴한 선택과 빠르고 안정적인 선택 사이에 장단점이 있습니다."),
    ("event_port", "4. 돌발 상황", "배송 지연, 환율 변화, 재고 부족 같은 문제가 생길 수 있습니다. 추가 비용을 지불해 위험을 낮추거나, 고객과 협의해 비용을 아끼는 등 상황에 맞는 결정을 내려야 합니다."),
]


def render() -> None:
    page_header("무역 가이드", "게임을 진행하는 데 꼭 필요한 내용만 모았습니다.")
    st.write("한 나라에서 상품을 사거나 만들어 다른 나라의 고객에게 판매하는 사업입니다. TradeQuest에서는 플레이어가 한국의 무역회사 대표가 되어 해외 고객을 찾고, 상품을 준비해 판매합니다.")

    for column, (index, (icon, title, text)) in zip(st.columns(4), enumerate(TOPICS)):
        with column.container(border=True, key=f"card_guide_{index}"):
            html(f'<div class="tq-guide">{icons.tag(icon, 240)}<h3>{title}</h3><p>{text}</p></div>')

    st.warning("게임에 표시되는 환율, 가격, 운임, 수요, 일정 및 확률은 게임 밸런스를 위한 가상 값입니다. 실제 수출입 업무의 견적·관세·통관·법률 판단에 사용하면 안 됩니다.")
