# TradeQuest v6 타이틀 아트 통합

## 변경 내용
- 사용자가 제공한 `TradeQuest_title_C.png`를 `assets/title/title_background.png`로 추가했다.
- 이전 타이틀 화면의 별도 지도 카드, 로고 텍스트, 직원 GIF 표시를 제거하고 새 타이틀 일러스트를 전체 16:9 배경으로 사용한다.
- 이어하기 / 새 게임 / 설정 메뉴를 이미지 좌측 하단의 어두운 반투명 패널로 배치한다.
- 새 게임은 기존과 동일하게 이지·하드 모드를 선택하고, 현재 세이브 백업 확인 후 새 회사를 생성한다.
- BGM 컴포넌트는 기존의 고정 키를 재사용해 타이틀과 게임 화면 사이에서 재생 상태를 유지한다.
- 이어하기는 현재 저장된 난이도와 데이터를 그대로 불러온다.

## 유지한 사항
- `settings.reset_game(mode)`와 자동 백업 동작
- 타이틀에서 이어하기 및 설정 진입
- 기존 홈 화면, 지도, 게임 애니메이션, BGM 파일과 컴포넌트
- SQLite 스키마와 게임 로직

## 파일
- 배경: `assets/title/title_background.png` (1280×720 PNG)
- 타이틀 UI: `ui/title_screen.py`

## 검증
- `PYTHONPATH=. pytest -q`: 103개 테스트 통과
- `python -m compileall -q .`: 통과
- Streamlit 패키지가 작업 검증 환경에 설치되어 있지 않아 실제 Streamlit 브라우저 클릭 테스트는 수행하지 못했다. 최종 실행 환경에서 이어하기, 새 게임, BGM 전환을 확인해야 한다.
