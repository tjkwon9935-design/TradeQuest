> 업데이트: 홈의 지도·배·파도는 이후 `MAP_SCENE_INTEGRATION_20261210.md`의 캔버스 지도로 교체되었다. 직원 안내 캐릭터 GIF는 이 문서 그대로 사용한다.

# 홈 화면 애니메이션 통합 — 2026-12-10

## 적용 자산

- `assets/animations/cargo_ship_idle.gif`: 8프레임 무역선 루프
- `assets/animations/ocean_wave.gif`: 8프레임 파도 루프
- `assets/animations/trade_assistant_idle.gif`: 8프레임 애니메이션 안내 캐릭터
- 각 PNG 스프라이트 시트와 첫 프레임 정지 PNG도 함께 보관

## 홈 화면 상태 연동

- 활성 계약 `step=supplier`: 한국 항구에서 대기 / 공급업체 선택 안내
- 활성 계약 `step=shipping`: 출항 준비 위치 / 운송 선택 안내
- 활성 계약 `step=event`: 항로 중간 위치 / 돌발 상황 대응 안내
- 최근 정산 계약 있음: 한국 항구 귀항 위치 / 최근 거래 결과 안내
- 진행 중 거래 및 정산 기록 없음: 한국 항구 대기

선박의 위치는 거래 상태에서 결정되고, CSS transition으로 상태 변경 시 부드럽게 이동한다. 선박·파도·직원은 GIF로 반복 재생한다. `prefers-reduced-motion` 환경에서는 각 GIF의 첫 프레임 PNG를 표시한다.

## 범위

- 기존 게임 규칙, 거래 계산, DB 스키마 및 저장 데이터는 변경하지 않는다.
- 기존 무역 지도에서 정적 배 표식만 제거하고 실제 애니메이션 자산을 올린다.
- 설정의 무역 지도 표시 옵션과 기존 홈 화면 미션/제안/성장 요약은 유지한다.
