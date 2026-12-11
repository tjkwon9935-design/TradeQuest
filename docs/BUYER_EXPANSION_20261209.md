# TradeQuest v6 거래처 확장 (2026-12-09)

## 변경 내용
- 기존 일본 거래처 9곳은 이름, ID, 조건을 유지했습니다.
- 신규 거래처 9곳을 추가해 총 18곳으로 확장했습니다.
- 회사 등급별 누적 해금 수는 Lv.1 6곳, Lv.2 12곳, Lv.3 18곳입니다.
- 새 거래처는 기존 상품군(food, beauty, components, lifestyle)을 재사용합니다. 신규 상품 마스터나 DB 테이블은 추가하지 않았습니다.
- 거래처별 거래 성향(buyer_style)을 거래처 상세 정보에 표시합니다.
- 새 거래처 엠블럼 파일이 아직 없으면 공통 거래처 픽셀 아이콘으로 표시합니다. 생성한 PNG를 지정 파일명으로 넣으면 자동 교체됩니다.

## 신규 거래처와 엠블럼 파일명
| 해금 등급 | 거래처 | 파일명 |
|---|---|---|
| Lv.1 | 도쿄 라이프 셀렉트 | buyer_tokyo_life.png |
| Lv.1 | 치바 푸드 마켓 | buyer_chiba.png |
| Lv.1 | 고베 데일리 쇼핑 | buyer_kobe_daily.png |
| Lv.2 | 후쿠오카 프리미엄 푸드 | buyer_fukuoka_premium.png |
| Lv.2 | 사이타마 뷰티 파트너스 | buyer_saitama.png |
| Lv.2 | 시즈오카 테크 서플라이 | buyer_shizuoka.png |
| Lv.3 | 도쿄 그랜드 리테일 | buyer_tokyo_grand.png |
| Lv.3 | 오사카 프리미엄 브랜드 그룹 | buyer_osaka_premium.png |
| Lv.3 | 나고야 어드밴스드 인더스트리 | buyer_nagoya_advanced.png |

## 저장 데이터 호환
SQLite 관계도 초기화 과정에서 신규 거래처 ID를 `INSERT OR IGNORE`로 추가합니다. 기존 회사 자금, 평판, 정산 내역, 거래처 관계도는 초기화하거나 덮어쓰지 않습니다.

## 테스트
등급별 해금 수, 거래처 ID/이름 중복, 거래 수익성, 아이콘 대체 표시, 기존 정산/재주문/관계도 흐름을 회귀 테스트합니다.
