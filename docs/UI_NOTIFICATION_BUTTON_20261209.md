# TradeQuest v6 — 알림 버튼 위치 변경

## 변경 사항
- 왼쪽 세로 메뉴에서 `알림` 항목을 제거했습니다.
- 상단 HUD의 `TradeQuest` 로고·게임명 바로 옆에 원형 알림 버튼을 배치했습니다.
- 기존 `assets/icons/bell.png` 픽셀 아이콘을 버튼 안에 사용했습니다.
- 읽지 않은 알림이 있으면 버튼 우측 상단에 개수 배지가 표시됩니다. 9건 초과는 `9+`로 표시합니다.
- 알림 버튼을 누르면 기존 알림 센터 화면으로 이동합니다.
- 알림 기록, 읽음 처리, 필터, 알림 생성 로직은 변경하지 않았습니다.

## 기술 메모
- 버튼 key: `top_notification_bell`
- 이동 대상: `알림`
- 동일 위젯 키가 한 번의 실행에서 중복 생성되지 않도록 app.py의 하단 HUD 재렌더 호출을 제거했습니다. 현재 화면의 상태 변경 함수는 기존 코드에서 `st.rerun()` 또는 버튼 callback을 사용합니다.
- 읽지 않은 알림 수는 기존 Repository 함수 `get_unread_notification_count()`에서 가져옵니다.

## 검증
- 전체 Python 파일 구문 검사
- 기존 pytest 전체 실행
- UI는 로컬 Streamlit 브라우저에서 최종 확인 필요


## 2026-12-09 visual adjustment

- Removed the circular background, border, and shadow around the notification control.
- Kept only the pixel-art bell illustration as the visible control.
- Kept the unread count as a small red circular badge at the bell’s upper-right corner.
- The count is hidden when there are no unread notifications; 10 or more are displayed as `9+`.
