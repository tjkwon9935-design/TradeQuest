"""세이브별 난이도 프로필. 기본값은 현재 Hard Mode V3다."""

from __future__ import annotations

from copy import deepcopy

EASY = "easy"
HARD = "hard"
MODE_LABELS = {EASY: "이지 모드", HARD: "하드 모드"}

# Easy는 20시간 하드모드 적용 전 Long Term Balance의 기존 규칙을 보존한다.
# Hard는 현재 20시간 목표 Hard Mode V3의 규칙이다.
PROFILES = {
    EASY: {
        "rank_rules": {
            2: (6, 58, 2_000_000),
            3: (18, 78, 18_000_000),
            4: (36, 90, 40_000_000),
        },
        "grade_delta": {"S": 7, "A": 5, "B": 3, "C": -4},
        "late_penalty": 3,
        "reputation_gain_multiplier": 0.45,
        "reorder_min_score": {1: 45, 2: 60, 3: 75},
        "reorder_percent": {1: (110, 99), 2: (120, 98), 3: (130, 97)},
        "recontract_min_score": 65,
        "procurement_cost_multiplier": 1.03,
        "quote_min_price_ratio": 0.80,
        "quote_max_price_ratio": 1.20,
        "base_quote_acceptance": 72.0,
        "max_quote_acceptance": 92.0,
        "quote_under_target_slope": 150.0,
        "quote_over_target_slope": 210.0,
        "reputation_quote_weight": 0.20,
        "sales_quote_bonus_per_level": 4.0,
        "mastery_probability_bonus_per_level": 1.5,
        "grade_thresholds": {"S": 85, "A": 75, "B": 60},
        "monthly_fixed_costs": {
            "office_rent": 280_000,
            "office_operations": 120_000,
            "sales_salary_per_level": 250_000,
            "logistics_salary_per_level": 300_000,
        },
        "bonus_objectives": [
            {"id": "on_time", "icon": "bonus_on_time", "title": "정시 납품", "description": "약속한 납기 안에 상품을 전달하세요.", "reward_cash": 70_000, "reward_reputation": 1, "condition": "on_time"},
            {"id": "profit_goal", "icon": "bonus_profit_goal", "title": "수익 목표", "description": "이번 거래에서 매출의 8% 이상을 순이익으로 남기세요.", "reward_cash": 100_000, "reward_reputation": 0, "condition": "profit_margin_8"},
            {"id": "quality_goal", "icon": "bonus_quality_goal", "title": "안정적인 거래", "description": "상품·운송 안정성 평가 18점 이상을 달성하세요.", "reward_cash": 80_000, "reward_reputation": 1, "condition": "quality_18"},
            {"id": "customer_goal", "icon": "bonus_customer_goal", "title": "고객 만족", "description": "고객 대응 평가 18점 이상을 달성하세요.", "reward_cash": 70_000, "reward_reputation": 1, "condition": "customer_18"},
        ],
        "sales_upgrade_description": "가격 제안과 거래 협상에 도움을 줍니다. 거래 성사 확률이 레벨당 4%p 증가합니다.",
        "mode_description": "기존 장기 운영 밸런스. 거래와 성장을 비교적 수월하게 경험할 수 있습니다.",
    },
    HARD: {
        "rank_rules": {
            2: (12, 52, 1_500_000),
            3: (54, 65, 16_000_000),
            4: (150, 88, 95_000_000),
        },
        "grade_delta": {"S": 4, "A": 3, "B": 2, "C": -5},
        "late_penalty": 4,
        "reputation_gain_multiplier": 0.20,
        "reorder_min_score": {1: 48, 2: 60, 3: 75},
        "reorder_percent": {1: (105, 100), 2: (110, 99), 3: (115, 98)},
        "recontract_min_score": 65,
        "procurement_cost_multiplier": 1.10,
        "quote_min_price_ratio": 0.90,
        "quote_max_price_ratio": 1.20,
        "base_quote_acceptance": 60.0,
        "max_quote_acceptance": 84.0,
        "quote_under_target_slope": 120.0,
        "quote_over_target_slope": 180.0,
        "reputation_quote_weight": 0.10,
        "sales_quote_bonus_per_level": 2.0,
        "mastery_probability_bonus_per_level": 1.0,
        "grade_thresholds": {"S": 92, "A": 84, "B": 72},
        "monthly_fixed_costs": {
            "office_rent": 450_000,
            "office_operations": 250_000,
            "sales_salary_per_level": 100_000,
            "logistics_salary_per_level": 120_000,
        },
        "bonus_objectives": [
            {"id": "on_time", "icon": "bonus_on_time", "title": "정시 납품", "description": "약속한 납기 안에 상품을 전달하세요.", "reward_cash": 60_000, "reward_reputation": 1, "condition": "on_time"},
            {"id": "profit_goal", "icon": "bonus_profit_goal", "title": "수익 목표", "description": "이번 거래에서 매출의 12% 이상을 순이익으로 남기세요.", "reward_cash": 80_000, "reward_reputation": 0, "condition": "profit_margin_12"},
            {"id": "quality_goal", "icon": "bonus_quality_goal", "title": "안정적인 거래", "description": "상품·운송 안정성 평가 18점 이상을 달성하세요.", "reward_cash": 70_000, "reward_reputation": 1, "condition": "quality_18"},
            {"id": "customer_goal", "icon": "bonus_customer_goal", "title": "고객 만족", "description": "고객 대응 평가 17점 이상을 달성하세요.", "reward_cash": 60_000, "reward_reputation": 1, "condition": "customer_17"},
        ],
        "sales_upgrade_description": "가격 제안과 거래 협상에 도움을 줍니다. 거래 성사 확률이 레벨당 2%p 증가합니다.",
        "mode_description": "20시간 목표 장기 운영 난이도. 가격 협상·원가·평판·거래처 관리를 신중하게 해야 합니다.",
    },
}

CURRENT_MODE = HARD


def get_profile(mode: str | None) -> dict:
    key = mode if mode in PROFILES else HARD
    return deepcopy(PROFILES[key])


def apply_mode(mode: str | None) -> str:
    """Apply the selected save profile to pure game-rule modules for this process."""
    global CURRENT_MODE
    key = mode if mode in PROFILES else HARD
    profile = PROFILES[key]

    from core import game_data, game_engine, growth

    growth.RANK_RULES = deepcopy(profile["rank_rules"])
    growth.GRADE_DELTA = deepcopy(profile["grade_delta"])
    growth.LATE_PENALTY = int(profile["late_penalty"])
    growth.REPUTATION_GAIN_MULTIPLIER = float(profile["reputation_gain_multiplier"])
    growth.REORDER_MIN_SCORE = deepcopy(profile["reorder_min_score"])
    growth.REORDER_PERCENT = deepcopy(profile["reorder_percent"])
    growth.RECONTRACT_MIN_SCORE = int(profile["recontract_min_score"])

    game_engine.PROCUREMENT_COST_MULTIPLIER = float(profile["procurement_cost_multiplier"])
    game_engine.QUOTE_MIN_PRICE_RATIO = float(profile["quote_min_price_ratio"])
    game_engine.QUOTE_MAX_PRICE_RATIO = float(profile["quote_max_price_ratio"])
    game_engine.BASE_QUOTE_ACCEPTANCE = float(profile["base_quote_acceptance"])
    game_engine.MAX_QUOTE_ACCEPTANCE = float(profile["max_quote_acceptance"])
    game_engine.QUOTE_UNDER_TARGET_SLOPE = float(profile["quote_under_target_slope"])
    game_engine.QUOTE_OVER_TARGET_SLOPE = float(profile["quote_over_target_slope"])
    game_engine.REPUTATION_QUOTE_WEIGHT = float(profile["reputation_quote_weight"])
    game_engine.SALES_QUOTE_BONUS_PER_LEVEL = float(profile["sales_quote_bonus_per_level"])
    game_engine.MASTERY_PROBABILITY_BONUS_PER_LEVEL = float(profile["mastery_probability_bonus_per_level"])
    game_engine.GRADE_THRESHOLDS = deepcopy(profile["grade_thresholds"])

    game_data.MONTHLY_FIXED_COSTS.clear()
    game_data.MONTHLY_FIXED_COSTS.update(deepcopy(profile["monthly_fixed_costs"]))
    game_data.BONUS_OBJECTIVES[:] = deepcopy(profile["bonus_objectives"])
    game_data.UPGRADES["sales"]["description"] = profile["sales_upgrade_description"]

    CURRENT_MODE = key
    return key
