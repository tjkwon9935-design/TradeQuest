# TradeQuest v6 픽셀 아트 적용 내역

이번 업데이트에서 제공된 두 스프라이트 시트를 개별 32×32 RGBA PNG로 분리해 `assets/icons/`에 반영했습니다.

## 1. 신규 거래처 9개

첫 번째 이미지의 3×3 배열을 왼쪽 위부터 순서대로 분리했습니다.

- `buyer_tokyo_life.png`
- `buyer_chiba.png`
- `buyer_kobe_daily.png`
- `buyer_fukuoka_premium.png`
- `buyer_saitama.png`
- `buyer_shizuoka.png`
- `buyer_tokyo_grand.png`
- `buyer_osaka_premium.png`
- `buyer_nagoya_advanced.png`

## 2. 게임 시스템 아이콘 21개

두 번째 이미지의 4열 배열에서 빈 칸(7, 8, 24번)을 제외하고 왼쪽 위부터 순서대로 분리했습니다.

| 기능 | 파일명 |
|---|---|
| 시장 동향 | `trend_food_season.png`, `trend_beauty_competition.png`, `trend_component_demand.png`, `trend_lifestyle_promotion.png`, `trend_buyer_caution.png`, `trend_steady_market.png` |
| 경영 방침 | `policy_balanced.png`, `policy_cost_saving.png`, `policy_quality_first.png`, `policy_delivery_first.png`, `policy_customer_first.png` |
| 거래 보너스 | `bonus_on_time.png`, `bonus_profit_goal.png`, `bonus_quality_goal.png`, `bonus_customer_goal.png` |
| 월 고정비 | `cost_office_rent.png`, `cost_office_operations.png`, `cost_sales_salary.png`, `cost_logistics_salary.png` |
| 거래처 관계 | `relationship_partner.png`, `relationship_recovery.png` |

## 3. 화면 적용 위치

- 시장 탐색: 월간 시장 동향 아이콘
- 회사 성장: 5개 경영 방침 카드와 월 고정비 4종
- 거래 진행: 이번 거래의 보너스 목표 아이콘
- 거래처 보기 및 회사 성장의 거래처 관계: 일반 관계 / 관계 회복 아이콘

## 4. 적용 규격

모든 분리 아이콘은 투명 배경 RGBA PNG, 32×32 픽셀입니다. 원본은 `assets/source_sheets/`에 보관했습니다.
