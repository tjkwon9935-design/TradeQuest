# 일본 열도 추가 하향 조정 v3 — 2026-12-10

- 기준: `TradeQuest_v6_Japan_Territory_Lowered_v2.zip`
- 요청 반영: 직전 v2 위치에서 일본 열도 전체를 지도 좌표 기준으로 추가 54px 아래로 이동
- 생성 스크립트: `tools/make_map_assets.py`의 `JP_OFFSET_Y`를 `28.0`에서 `82.0`으로 변경
- 일본 확대 비율: `1.14` 유지
- 일본 도시 12곳의 지도 핀과 일본 측 항로 경유점: 동일한 일본 지형 변환 적용
- 한국 본사 `[166, 82]`와 출발 항구 `[267, 120]`: 변경 없음
- 가장 아래쪽 항로 경유점: y=253, 지도 높이 270px 안에 유지
- 일본 거래처, 게임 데이터, 거래 계산 및 DB 스키마: 변경 없음

검증:
- `python -m pytest -q`: 73 passed
- `ui.map_scene` 미리보기 Chromium 렌더링: 브라우저 오류 없음
- 최종 지도 미리보기: `TradeQuest_v6_Japan_Down_54_Preview.png` (프로젝트 ZIP 외부 제공)
