"""TradeQuest v6 game content and balance data.

All prices, costs, market trends, probabilities and event effects are fictional
balance values for the game. They are not real-world quotations or forecasts.
"""

OPPORTUNITIES = [
    {
        "id": "JP_YUZU_01", "buyer": "도쿄 미라이 트레이딩", "market": "일본", "flag": "🇯🇵",
        "product": "한국산 유자차", "quantity": 100, "unit": "박스", "target_unit_price": 43_200,
        "base_unit_cost": 24_500, "deadline_days": 10, "risk_label": "낮음", "risk_score": 25,
        "product_group": "food", "required_rank": 1,
        "description": "일본 소매점 체인에서 겨울 시즌용 유자차를 찾고 있습니다.",
        "hook": "안정적인 첫 수출 거래", "buyer_preference": "납기와 가격의 균형", "buyer_style": "납기와 가격의 균형형",
    },
    {
        "id": "JP_COSMETICS_01", "buyer": "오사카 뷰티 셀렉트", "market": "일본", "flag": "🇯🇵",
        "product": "한국 화장품 세트", "quantity": 60, "unit": "세트", "target_unit_price": 57_000,
        "base_unit_cost": 35_000, "deadline_days": 9, "risk_label": "보통", "risk_score": 45,
        "product_group": "beauty", "required_rank": 1,
        "description": "온라인 판매 확대를 위해 경쟁력 있는 K-뷰티 상품을 찾는 바이어입니다.",
        "hook": "브랜드와 가격 경쟁", "buyer_preference": "가격 경쟁력과 상품 품질", "buyer_style": "가격·브랜드 비교형",
    },
    {
        "id": "JP_COMPONENTS_01", "buyer": "나고야 테크 파츠", "market": "일본", "flag": "🇯🇵",
        "product": "한국산 전자부품", "quantity": 20, "unit": "묶음", "target_unit_price": 430_000,
        "base_unit_cost": 320_000, "deadline_days": 8, "risk_label": "높음", "risk_score": 75,
        "product_group": "components", "required_rank": 1,
        "description": "생산 일정에 맞춰 안정적으로 공급할 수 있는 부품 파트너를 찾습니다.",
        "hook": "높은 단가와 납기 압박", "buyer_preference": "품질과 공급 안정성", "buyer_style": "품질·공급 안정성 중시형",
    },

    {
        "id": "JP_TOKYO_LIFE_01", "buyer": "도쿄 라이프 셀렉트", "market": "일본", "flag": "🇯🇵",
        "product": "한국 생활용품 세트", "quantity": 80, "unit": "세트", "target_unit_price": 32_000,
        "base_unit_cost": 19_000, "deadline_days": 12, "risk_label": "낮음", "risk_score": 28,
        "product_group": "lifestyle", "required_rank": 1,
        "description": "도쿄의 생활잡화 매장에 진열할 실용적인 한국 생활용품을 찾고 있습니다.",
        "hook": "생활용품 첫 납품", "buyer_preference": "상품 구성과 안정적인 납기", "buyer_style": "생활소비재 구성 중시형",
    },
    {
        "id": "JP_CHIBA_FOOD_01", "buyer": "치바 푸드 마켓", "market": "일본", "flag": "🇯🇵",
        "product": "한국 즉석라면", "quantity": 180, "unit": "박스", "target_unit_price": 15_500,
        "base_unit_cost": 9_800, "deadline_days": 13, "risk_label": "낮음", "risk_score": 25,
        "product_group": "food", "required_rank": 1,
        "description": "지역 슈퍼마켓의 한국 식품 코너를 확대하기 위해 인기 라면을 찾습니다.",
        "hook": "가격 경쟁력 있는 식품 납품", "buyer_preference": "합리적인 단가와 꾸준한 공급", "buyer_style": "가격 민감·안정 납기형",
    },
    {
        "id": "JP_KOBE_DAILY_01", "buyer": "고베 데일리 쇼핑", "market": "일본", "flag": "🇯🇵",
        "product": "한국 디자인 문구", "quantity": 180, "unit": "세트", "target_unit_price": 13_500,
        "base_unit_cost": 7_600, "deadline_days": 12, "risk_label": "보통", "risk_score": 38,
        "product_group": "lifestyle", "required_rank": 1,
        "description": "매장 진열을 자주 바꾸는 라이프스타일 편집숍으로, 개성 있는 한국 문구를 찾습니다.",
        "hook": "감각적인 소형 상품", "buyer_preference": "디자인과 다양한 상품 구성", "buyer_style": "소량 다품종·디자인 중시형",
    },
    {
        "id": "JP_SEAWEED_01", "buyer": "후쿠오카 푸드 링크", "market": "일본", "flag": "🇯🇵",
        "product": "한국산 조미김", "quantity": 200, "unit": "박스", "target_unit_price": 21_000,
        "base_unit_cost": 12_500, "deadline_days": 11, "risk_label": "낮음", "risk_score": 20,
        "product_group": "food", "required_rank": 2,
        "description": "규슈 지역 마트에 들어갈 조미김을 찾습니다.", "hook": "대량 식품 납품", "buyer_preference": "합리적인 가격", "buyer_style": "합리적 대량 구매형",
    },
    {
        "id": "JP_RAMEN_01", "buyer": "삿포로 노스 마트", "market": "일본", "flag": "🇯🇵",
        "product": "한국 전통 약과 선물세트", "quantity": 220, "unit": "박스", "target_unit_price": 24_000,
        "base_unit_cost": 14_500, "deadline_days": 11, "risk_label": "보통", "risk_score": 38,
        "product_group": "food", "required_rank": 2,
        "description": "한국 전통 간식 기획전을 준비하는 바이어입니다. 개별 포장과 선물용 구성을 갖춘 약과 세트를 찾습니다.", "hook": "전통 간식 선물 기획전", "buyer_preference": "선물용 구성과 안정적인 공급", "buyer_style": "시즌 기획·선물 구성 중시형",
    },
    {
        "id": "JP_KIMCHI_01", "buyer": "교토 델리 하우스", "market": "일본", "flag": "🇯🇵",
        "product": "한국 포장김치", "quantity": 120, "unit": "박스", "target_unit_price": 38_000,
        "base_unit_cost": 23_000, "deadline_days": 8, "risk_label": "높음", "risk_score": 65,
        "product_group": "food", "required_rank": 2,
        "description": "신선도가 중요한 김치를 정기 판매하려 합니다.", "hook": "신선식품의 납기 싸움", "buyer_preference": "빠른 납품", "buyer_style": "신선도·빠른 납기 중시형",
    },

    {
        "id": "JP_FUKUOKA_PREMIUM_01", "buyer": "후쿠오카 프리미엄 푸드", "market": "일본", "flag": "🇯🇵",
        "product": "한국 프리미엄 장류 세트", "quantity": 240, "unit": "세트", "target_unit_price": 49_000,
        "base_unit_cost": 29_000, "deadline_days": 10, "risk_label": "보통", "risk_score": 45,
        "product_group": "food", "required_rank": 2,
        "description": "백화점 식품관과 프리미엄 마트에 공급할 고추장·된장·쌈장 등 한국 전통 장류 선물 구성을 찾습니다.",
        "hook": "프리미엄 전통 식품 거래", "buyer_preference": "일정한 품질과 선물용 구성", "buyer_style": "대량 주문·품질 중시형",
    },
    {
        "id": "JP_SAITAMA_BEAUTY_01", "buyer": "사이타마 뷰티 파트너스", "market": "일본", "flag": "🇯🇵",
        "product": "K-뷰티 선케어 세트", "quantity": 85, "unit": "세트", "target_unit_price": 52_000,
        "base_unit_cost": 30_500, "deadline_days": 10, "risk_label": "높음", "risk_score": 58,
        "product_group": "beauty", "required_rank": 2,
        "description": "리뷰와 재구매율을 중요하게 보는 화장품 유통사로, 자외선 차단 기능과 사용감을 검증한 한국 선케어 제품을 찾습니다.",
        "hook": "기능성 선케어 납품", "buyer_preference": "제품 품질과 브랜드 신뢰도", "buyer_style": "품질 우선·프리미엄 수용형",
    },
    {
        "id": "JP_SHIZUOKA_TECH_01", "buyer": "시즈오카 테크 서플라이", "market": "일본", "flag": "🇯🇵",
        "product": "산업용 온습도 센서 모듈", "quantity": 24, "unit": "묶음", "target_unit_price": 475_000,
        "base_unit_cost": 348_000, "deadline_days": 10, "risk_label": "높음", "risk_score": 70,
        "product_group": "components", "required_rank": 2,
        "description": "공장 설비와 보관 시설에 적용할 정밀 온습도 센서 모듈을 찾습니다. 측정 정확도와 공급 안정성을 중요하게 봅니다.",
        "hook": "산업용 정밀 센서 공급", "buyer_preference": "측정 정확도와 안정 공급", "buyer_style": "안정 공급·정밀 품질 중시형",
    },
    {
        "id": "JP_LIVING_01", "buyer": "요코하마 라이프 스토어", "market": "일본", "flag": "🇯🇵",
        "product": "한국 스테인리스 보온 텀블러 세트", "quantity": 110, "unit": "세트", "target_unit_price": 29_000,
        "base_unit_cost": 17_200, "deadline_days": 12, "risk_label": "낮음", "risk_score": 29,
        "product_group": "lifestyle", "required_rank": 3,
        "description": "새 매장과 온라인몰에서 판매할 보온·보냉 기능의 한국 스테인리스 텀블러 세트를 찾습니다.",
        "hook": "라이프스타일 신상품 납품", "buyer_preference": "실용성과 균형 잡힌 상품 구성", "buyer_style": "안정적 정기 구매형",
    },
    {
        "id": "JP_STATIONERY_01", "buyer": "고베 스튜디오 문구", "market": "일본", "flag": "🇯🇵",
        "product": "한국 캐릭터 굿즈 패키지", "quantity": 160, "unit": "세트", "target_unit_price": 17_500,
        "base_unit_cost": 10_200, "deadline_days": 11, "risk_label": "보통", "risk_score": 40,
        "product_group": "lifestyle", "required_rank": 3,
        "description": "일본의 캐릭터·문구 편집숍에서 판매할 한국 오리지널 캐릭터 키링, 파우치, 데스크 소품 패키지를 찾습니다.",
        "hook": "오리지널 캐릭터 굿즈 기획", "buyer_preference": "디자인 독창성과 상품 구성", "buyer_style": "디자인·한정 상품 중시형",
    },
    {
        "id": "JP_MACHINE_01", "buyer": "센다이 산업기공", "market": "일본", "flag": "🇯🇵",
        "product": "한국산 산업용 부품", "quantity": 15, "unit": "묶음", "target_unit_price": 520_000,
        "base_unit_cost": 390_000, "deadline_days": 8, "risk_label": "높음", "risk_score": 80,
        "product_group": "components", "required_rank": 3,
        "description": "설비 유지보수용 부품을 급히 구합니다.", "hook": "고단가 긴급 주문", "buyer_preference": "공급 안정성", "buyer_style": "공급 안정성 엄격형",
    },

    {
        "id": "JP_TOKYO_GRAND_01", "buyer": "도쿄 그랜드 리테일", "market": "일본", "flag": "🇯🇵",
        "product": "친환경 주방 수납용품 세트", "quantity": 240, "unit": "세트", "target_unit_price": 35_000,
        "base_unit_cost": 21_000, "deadline_days": 12, "risk_label": "보통", "risk_score": 48,
        "product_group": "lifestyle", "required_rank": 3,
        "description": "여러 매장에 동시에 공급할 재활용 소재 기반 주방 정리함과 수납용품을 찾고 있습니다. 대량 주문에 맞춘 가격 제안을 기대합니다.",
        "hook": "친환경 주방용품 대량 납품", "buyer_preference": "대량 공급 능력과 친환경 소재", "buyer_style": "대량 주문·가격 협상형",
    },
    {
        "id": "JP_OSAKA_PREMIUM_01", "buyer": "오사카 프리미엄 브랜드 그룹", "market": "일본", "flag": "🇯🇵",
        "product": "한국 프리미엄 두피 케어 세트", "quantity": 100, "unit": "세트", "target_unit_price": 72_000,
        "base_unit_cost": 42_000, "deadline_days": 9, "risk_label": "높음", "risk_score": 70,
        "product_group": "beauty", "required_rank": 3,
        "description": "프리미엄 편집숍 전용 두피 케어 상품을 기획하고 있습니다. 샴푸와 트리트먼트의 품질, 브랜드 이미지를 중시합니다.",
        "hook": "프리미엄 두피 케어 납품", "buyer_preference": "고급 품질과 브랜드 차별성", "buyer_style": "프리미엄 품질·브랜드 중시형",
    },
    {
        "id": "JP_NAGOYA_ADVANCED_01", "buyer": "나고야 어드밴스드 인더스트리", "market": "일본", "flag": "🇯🇵",
        "product": "정밀 모터 제어 모듈", "quantity": 32, "unit": "묶음", "target_unit_price": 590_000,
        "base_unit_cost": 430_000, "deadline_days": 7, "risk_label": "높음", "risk_score": 82,
        "product_group": "components", "required_rank": 3,
        "description": "정밀 장비 생산 라인에 투입할 모터 제어 모듈을 찾습니다. 제어 안정성, 부품 품질과 정확한 납기를 엄격하게 확인합니다.",
        "hook": "고난도 정밀 제어 모듈 계약", "buyer_preference": "높은 품질 기준과 정확한 납기", "buyer_style": "품질·납기 엄격 관리형",
    },
]

SUPPLIERS = {
    "budget": {"name": "가성비 공급사", "multiplier": 0.94, "lead_days": 5, "reliability": 72,
               "tagline": "매입 비용은 낮지만 납기와 품질 변수가 있습니다."},
    "balanced": {"name": "균형형 공급사", "multiplier": 1.00, "lead_days": 3, "reliability": 88,
                  "tagline": "가격, 속도, 안정성이 고르게 균형 잡혀 있습니다."},
    "premium": {"name": "프리미엄 공급사", "multiplier": 1.10, "lead_days": 2, "reliability": 98,
                "tagline": "비용은 높지만 납기와 품질이 안정적입니다."},
}

SHIPPING = {
    "economy": {"name": "일반 운송", "cost": 150_000, "days": 5, "reliability": 78,
                "tagline": "비용을 아낄 수 있지만 시간이 더 걸립니다."},
    "express": {"name": "빠른 운송", "cost": 350_000, "days": 2, "reliability": 98,
                "tagline": "운송비를 더 내고 납기 여유를 확보합니다."},
}

# 이벤트별 가중치. 상품군에 따라 어울리는 사건이 조금 더 자주 나오되, 모든 사건은 발생 가능하다.
EVENT_WEIGHTS = {
    "port_congestion": {"food": 1.8, "beauty": 1.2, "components": 1.3, "lifestyle": 1.6},
    "yen_depreciation": {"food": 1.0, "beauty": 1.4, "components": 1.2, "lifestyle": 1.0},
    "supplier_stock_shortage": {"food": 1.0, "beauty": 1.2, "components": 2.5, "lifestyle": 1.3},
    "quality_inspection": {"food": 1.7, "beauty": 2.2, "components": 2.5, "lifestyle": 1.1},
    "packaging_shortage": {"food": 2.2, "beauty": 1.4, "components": 1.0, "lifestyle": 1.8},
    "deadline_advance": {"food": 1.1, "beauty": 1.5, "components": 2.0, "lifestyle": 1.0},
    "freight_surcharge": {"food": 1.3, "beauty": 1.1, "components": 1.4, "lifestyle": 1.2},
    "document_mismatch": {"food": 1.1, "beauty": 1.2, "components": 1.6, "lifestyle": 1.0},
    "price_competition": {"food": 1.4, "beauty": 2.5, "components": 1.0, "lifestyle": 1.8},
    "weather_delay": {"food": 1.4, "beauty": 1.0, "components": 1.5, "lifestyle": 1.2},
}

EVENTS = {
    "port_congestion": {
        "title": "항만 및 물류 혼잡", "icon": "event_port",
        "story": "출발 항만의 작업량이 갑자기 늘어 배송이 늦어질 수 있습니다.",
        "choices": {
            "priority": {"label": "추가 비용을 내고 우선 처리", "icon": "choice_priority", "cost": 300_000, "delay": 0,
                         "revenue_multiplier": 1.0, "customer_score": 19, "trust_delta": 2,
                         "explanation": "비용을 더 들여 지연 위험을 낮췄습니다."},
            "notify": {"label": "고객에게 미리 알리고 일정 협의", "icon": "choice_notify", "cost": 0, "delay": 2,
                       "revenue_multiplier": 1.0, "customer_score": 20, "trust_delta": 3,
                       "explanation": "배송은 늦어질 수 있지만 고객과의 소통으로 신뢰를 지켰습니다."},
            "ignore": {"label": "추가 조치 없이 진행", "icon": "choice_ignore", "cost": 0, "delay": 3,
                       "revenue_multiplier": 1.0, "customer_score": 8, "trust_delta": -4,
                       "explanation": "비용은 아꼈지만 고객 만족도가 떨어질 수 있습니다."},
        },
    },
    "yen_depreciation": {
        "title": "엔화 가치 하락", "icon": "event_yen",
        "story": "계약 이후 엔화 가치가 낮아져 원화로 환산한 매출이 줄어들 수 있습니다.",
        "choices": {
            "hedge": {"label": "비용을 내고 환율을 고정", "icon": "choice_hedge", "cost": 80_000, "delay": 0,
                      "revenue_multiplier": 1.0, "customer_score": 17, "trust_delta": 1,
                      "explanation": "작은 비용을 지불해 환율 변동에 따른 매출 감소를 막았습니다."},
            "market": {"label": "추가 비용 없이 시장 환율을 적용", "icon": "choice_market", "cost": 0, "delay": 0,
                       "revenue_multiplier": 0.97, "customer_score": 16, "trust_delta": 0,
                       "explanation": "비용은 들지 않았지만 매출 환산액이 3% 줄었습니다."},
        },
    },
    "supplier_stock_shortage": {
        "title": "공급업체 재고 부족", "icon": "event_shortage",
        "story": "공급업체의 재고가 부족해 상품 준비가 늦어질 수 있습니다.",
        "choices": {
            "emergency": {"label": "긴급 대체 조달", "icon": "choice_emergency", "cost": 250_000, "delay": 0,
                           "revenue_multiplier": 1.0, "customer_score": 18, "trust_delta": 1,
                           "explanation": "추가 비용으로 대체 상품을 확보해 일정을 지켰습니다."},
            "wait": {"label": "기존 공급업체 입고 대기", "icon": "choice_wait", "cost": 0, "delay": 3,
                     "revenue_multiplier": 1.0, "customer_score": 13, "trust_delta": -2,
                     "explanation": "비용은 아꼈지만 상품 준비가 늦어졌습니다."},
        },
    },
    "quality_inspection": {
        "title": "상품 품질 검사 불합격", "icon": "event_quality",
        "story": "출고 전 검사에서 일부 상품이 바이어 기준에 미치지 못했습니다.",
        "choices": {
            "recheck": {"label": "재검수 후 출고", "icon": "choice_notify", "cost": 100_000, "delay": 1,
                         "quality_score_bonus": 1, "customer_score": 19, "trust_delta": 2,
                         "explanation": "재검수 비용이 들었지만 품질 문제를 줄였습니다."},
            "replace": {"label": "불량 상품을 새 상품으로 교체", "icon": "choice_emergency", "cost": 280_000, "delay": 0,
                        "quality_score_bonus": 2, "customer_score": 20, "trust_delta": 3,
                        "explanation": "교체 비용으로 품질과 고객 신뢰를 지켰습니다."},
            "discount": {"label": "할인 조건으로 납품", "icon": "choice_market", "cost": 0, "delay": 0,
                         "revenue_multiplier": 0.95, "customer_score": 12, "trust_delta": -1,
                         "explanation": "납품은 진행했지만 할인으로 수익이 줄고 만족도도 낮아졌습니다."},
        },
    },
    "packaging_shortage": {
        "title": "포장재 및 완충재 부족", "icon": "event_packaging",
        "story": "상품을 안전하게 포장할 자재가 부족해 출고 준비가 지연될 수 있습니다.",
        "choices": {
            "buy_pack": {"label": "긴급 포장재 확보", "icon": "choice_emergency", "cost": 150_000, "delay": 0,
                          "customer_score": 19, "trust_delta": 2, "explanation": "추가 비용을 들여 포장재를 확보하고 출고를 준비했습니다."},
            "substitute_pack": {"label": "대체 포장재 사용", "icon": "choice_market", "cost": 40_000, "delay": 1,
                                "customer_score": 16, "trust_delta": 1, "explanation": "대체 포장재로 비용을 줄였지만 준비 시간이 조금 늘었습니다."},
            "wait_pack": {"label": "기존 포장재 입고 대기", "icon": "choice_wait", "cost": 0, "delay": 2,
                          "customer_score": 11, "trust_delta": -2, "explanation": "비용은 들지 않았지만 출고가 늦어졌습니다."},
        },
    },
    "deadline_advance": {
        "title": "바이어의 납기 단축 요청", "icon": "event_deadline",
        "story": "바이어가 예상보다 빠른 납품을 요청했습니다. 일정과 비용을 다시 조정해야 합니다.",
        "choices": {
            "rush": {"label": "빠른 운송으로 전환", "icon": "choice_priority", "cost": 180_000, "delay": 0,
                     "shipping_days_delta": -1, "customer_score": 19, "trust_delta": 2,
                     "explanation": "추가 운송비로 바이어의 빠른 납기 요청에 대응했습니다."},
            "negotiate_time": {"label": "현실적인 납기 재협상", "icon": "choice_notify", "cost": 0, "delay": 0,
                               "deadline_extension": 2, "customer_score": 18, "trust_delta": 2,
                               "explanation": "바이어와 일정을 다시 합의해 무리한 비용을 피했습니다."},
            "keep_schedule": {"label": "기존 일정 유지", "icon": "choice_ignore", "cost": 0, "delay": 1,
                              "customer_score": 10, "trust_delta": -2, "explanation": "추가 비용은 없지만 바이어의 요청을 반영하지 못했습니다."},
        },
    },
    "freight_surcharge": {
        "title": "운송비 및 유류 할증", "icon": "event_freight",
        "story": "운송업체가 유류비와 추가 운임을 요청했습니다. 비용을 어떻게 나눌지 결정하세요.",
        "choices": {
            "pay_freight": {"label": "추가 운임 전액 부담", "icon": "choice_priority", "cost": 200_000, "delay": 0,
                             "customer_score": 19, "trust_delta": 2, "explanation": "추가 운임을 부담해 배송 조건을 유지했습니다."},
            "split_freight": {"label": "바이어와 비용 분담 협의", "icon": "choice_notify", "cost": 100_000, "delay": 0,
                              "customer_score": 17, "trust_delta": 1, "explanation": "바이어와 운임을 나눠 부담해 비용을 줄였습니다."},
            "slow_route": {"label": "저렴한 운송 경로로 변경", "icon": "choice_wait", "cost": 0, "delay": 2,
                           "customer_score": 12, "trust_delta": -1, "explanation": "운송비를 아꼈지만 배송 시간이 늘었습니다."},
        },
    },
    "document_mismatch": {
        "title": "수출 서류 정보 불일치", "icon": "event_documents",
        "story": "서류에 적힌 수량이나 상품 정보가 주문 내용과 일치하지 않습니다.",
        "choices": {
            "urgent_fix": {"label": "긴급 수정 후 제출", "icon": "choice_emergency", "cost": 120_000, "delay": 1,
                            "customer_score": 19, "trust_delta": 2, "explanation": "수정 비용과 시간이 들었지만 서류 오류를 바로잡았습니다."},
            "extend_docs": {"label": "고객에게 알리고 제출 기한 연장", "icon": "choice_notify", "cost": 0, "delay": 0,
                             "deadline_extension": 2, "customer_score": 17, "trust_delta": 1,
                             "explanation": "고객과 일정을 조정해 서류를 정확히 수정했습니다."},
            "submit_docs": {"label": "수정 없이 그대로 제출", "icon": "choice_ignore", "cost": 0, "delay": 0,
                            "customer_score": 6, "trust_delta": -4, "explanation": "비용은 아꼈지만 서류 오류로 고객 신뢰가 크게 낮아졌습니다."},
        },
    },
    "price_competition": {
        "title": "경쟁사의 가격 인하", "icon": "event_competition",
        "story": "경쟁사가 비슷한 상품의 가격을 낮췄습니다. 가격이나 품질 전략을 선택해야 합니다.",
        "choices": {
            "match_price": {"label": "판매 단가를 3% 낮춰 대응", "icon": "choice_market", "cost": 0, "delay": 0,
                             "unit_price_multiplier": 0.97, "customer_score": 18, "trust_delta": 1,
                             "explanation": "판매 단가를 3% 낮춰 가격 경쟁력을 확보했습니다. 대신 총매출도 그만큼 감소했습니다."},
            "show_quality": {"label": "품질과 서비스 차별화", "icon": "choice_hedge", "cost": 70_000, "delay": 0,
                             "quality_score_bonus": 2, "customer_score": 20, "trust_delta": 2,
                             "explanation": "추가 품질 관리로 가격 대신 상품 경쟁력을 강조했습니다."},
            "keep_price": {"label": "기존 가격 유지", "icon": "choice_ignore", "cost": 0, "delay": 0,
                           "customer_score": 11, "trust_delta": -1,
                           "explanation": "마진은 지켰지만 가격 경쟁에서 불리해졌습니다."},
        },
    },
    "weather_delay": {
        "title": "악천후와 해상 운항 지연", "icon": "event_weather",
        "story": "해상 기상 악화로 기존 항로의 운항 일정이 불안정해졌습니다.",
        "choices": {
            "reroute": {"label": "대체 항로 이용", "icon": "choice_priority", "cost": 250_000, "delay": 0,
                        "customer_score": 18, "trust_delta": 2, "explanation": "추가 운임으로 대체 항로를 확보했습니다."},
            "wait_weather": {"label": "기상 회복까지 대기", "icon": "choice_wait", "cost": 0, "delay": 3,
                             "customer_score": 12, "trust_delta": -2, "explanation": "운송비는 아꼈지만 날씨가 풀릴 때까지 기다려야 했습니다."},
            "air_transfer": {"label": "긴급 항공 운송으로 전환", "icon": "choice_emergency", "cost": 350_000, "delay": 0,
                             "shipping_days_delta": -2, "customer_score": 20, "trust_delta": 2,
                             "explanation": "비용은 크게 늘었지만 납기 위험을 줄였습니다."},
        },
    },
}

MARKET_TRENDS = [
    {"id": "food_season", "icon": "trend_food_season", "title": "겨울 식품 수요 상승", "story": "일본 바이어의 겨울 식품 문의가 늘었습니다.",
     "group_modifiers": {"food": 4}},
    {"id": "beauty_competition", "icon": "trend_beauty_competition", "title": "K-뷰티 가격 경쟁 심화", "story": "화장품 시장에서 가격 경쟁이 치열해졌습니다.",
     "group_modifiers": {"beauty": -4}},
    {"id": "component_demand", "icon": "trend_component_demand", "title": "전자부품 납기 수요 증가", "story": "부품 바이어가 안정적인 공급과 빠른 납기를 중요하게 보고 있습니다.",
     "group_modifiers": {"components": 3}},
    {"id": "lifestyle_promotion", "icon": "trend_lifestyle_promotion", "title": "생활용품 기획전 확대", "story": "일본 유통업체의 생활용품 기획전이 늘었습니다.",
     "group_modifiers": {"lifestyle": 3}},
    {"id": "buyer_caution", "icon": "trend_buyer_caution", "title": "바이어의 가격 검토 강화", "story": "바이어가 신규 거래의 가격 조건을 더 꼼꼼하게 비교합니다.",
     "group_modifiers": {"food": -2, "beauty": -2, "components": -2, "lifestyle": -2}},
    {"id": "steady_market", "icon": "trend_steady_market", "title": "안정적인 시장 분위기", "story": "시장 변동이 크지 않아 평소 조건으로 거래를 검토합니다.",
     "group_modifiers": {}},
]

COMPANY_POLICIES = {
    "balanced": {"name": "균형 경영", "description": "비용·품질·납기를 균형 있게 운영합니다.",
                 "supplier_cost_multiplier": 1.0, "shipping_cost_multiplier": 1.0,
                 "quality_score_bonus": 0, "delivery_bonus_days": 0, "customer_score_bonus": 0,
                 "quote_bonus": 0, "relationship_bonus": 0},
    "cost_saving": {"name": "원가 절감", "description": "상품 조달 비용을 3% 절감하지만 품질 관리에 부담이 생깁니다.",
                    "supplier_cost_multiplier": 0.97, "shipping_cost_multiplier": 1.0,
                    "quality_score_bonus": -1, "delivery_bonus_days": 0, "customer_score_bonus": 0,
                    "quote_bonus": 0, "relationship_bonus": 0},
    "quality_first": {"name": "품질 우선", "description": "품질 평가가 높아지지만 상품 조달 비용이 2% 증가합니다.",
                      "supplier_cost_multiplier": 1.02, "shipping_cost_multiplier": 1.0,
                      "quality_score_bonus": 2, "delivery_bonus_days": 0, "customer_score_bonus": 0,
                      "quote_bonus": 0, "relationship_bonus": 0},
    "delivery_first": {"name": "납기 우선", "description": "배송 일정에 여유를 확보하지만 운송비가 4% 증가합니다.",
                       "supplier_cost_multiplier": 1.0, "shipping_cost_multiplier": 1.04,
                       "quality_score_bonus": 0, "delivery_bonus_days": 1, "customer_score_bonus": 0,
                       "quote_bonus": 0, "relationship_bonus": 0},
    "customer_first": {"name": "고객 관계 우선", "description": "고객 대응 평가와 거래처 관계도 향상에 유리합니다.",
                       "supplier_cost_multiplier": 1.0, "shipping_cost_multiplier": 1.0,
                       "quality_score_bonus": 0, "delivery_bonus_days": 0, "customer_score_bonus": 2,
                       "quote_bonus": 1, "relationship_bonus": 2},
}

MONTHLY_FIXED_COSTS = {
    # 20시간 난이도: 사무실 기본 운영비 월 700,000원. 직원 급여는
    # 고용 선택이 가능하도록 레벨당 별도로, 기존보다 낮은 단가로 부과한다.
    "office_rent": 450_000,
    "office_operations": 250_000,
    "sales_salary_per_level": 100_000,
    "logistics_salary_per_level": 120_000,
}

BONUS_OBJECTIVES = [
    {"id": "on_time", "icon": "bonus_on_time", "title": "정시 납품", "description": "약속한 납기 안에 상품을 전달하세요.",
     "reward_cash": 60_000, "reward_reputation": 1, "condition": "on_time"},
    {"id": "profit_goal", "icon": "bonus_profit_goal", "title": "수익 목표", "description": "이번 거래에서 매출의 12% 이상을 순이익으로 남기세요.",
     "reward_cash": 80_000, "reward_reputation": 0, "condition": "profit_margin_12"},
    {"id": "quality_goal", "icon": "bonus_quality_goal", "title": "안정적인 거래", "description": "상품·운송 안정성 평가 18점 이상을 달성하세요.",
     "reward_cash": 70_000, "reward_reputation": 1, "condition": "quality_18"},
    {"id": "customer_goal", "icon": "bonus_customer_goal", "title": "고객 만족", "description": "고객 대응 평가 17점 이상을 달성하세요.",
     "reward_cash": 60_000, "reward_reputation": 1, "condition": "customer_17"},
]

UPGRADES = {
    "sales": {"name": "영업 담당자 고용", "cost": 4_000_000,
              "description": "가격 제안과 거래 협상에 도움을 줍니다. 거래 성사 확률이 레벨당 2%p 증가합니다.",
              "column": "sales_level", "max_level": 3},
    "logistics": {"name": "물류 담당자 고용", "cost": 5_000_000,
                  "description": "배송 일정을 더 효율적으로 관리합니다. 운송 기간이 레벨당 1일 단축됩니다.",
                  "column": "logistics_level", "max_level": 2},
}
