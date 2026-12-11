# TradeQuest v6 — buyer_id 오류 수정 내역

## 증상

재주문이 가능한 상태에서 홈 화면의 거래처 요약, 시장 탐색 또는 거래처 보기 화면을 렌더링할 때 `KeyError: 'buyer_id'`가 발생할 수 있었습니다.

## 원인

`core/growth.py`의 `build_reorder()`가 재주문 제안을 만들 때 `id`와 `source_offer_id`는 설정했지만, UI와 Repository가 공통 키로 사용하는 `buyer_id`를 포함하지 않았습니다.

최초 제안과 관계 회복 제안에는 `buyer_id`가 있었지만 일반 재주문 제안에는 없었습니다. 그런데 `ui/growth_view.py`, `ui/market.py`, `ui/buyers.py`는 모든 제안에 `buyer_id`가 있다고 가정하고 있었습니다.

## 수정 내용

1. `core/growth.py`
   - `build_reorder()`가 원본 거래처 ID를 `buyer_id`로 함께 반환하도록 수정했습니다.

2. `database/repository.py`
   - `_buyer_id()`가 `buyer_id` → `source_offer_id` → `id` 순서로 안전하게 원본 거래처 ID를 확인하도록 보강했습니다.
   - `get_offers()`가 최초 거래, 재주문, 관계 회복 제안을 모두 반환하기 전에 `buyer_id`를 정규화하도록 수정했습니다.

3. `ui/icons.py`
   - 거래처 ID와 픽셀 엠블럼 파일을 명시적으로 연결했습니다.
   - 알 수 없는 ID가 들어오면 예외 대신 기본 거래처 아이콘을 반환하도록 보강했습니다.

4. `tests/test_gameplay_expansion.py`
   - 최초 거래 후 재주문이 해금된 상황을 만들고, 모든 가용 제안에 `buyer_id`가 존재하며 원본 거래처 ID와 일치하는지 확인하는 회귀 테스트를 추가했습니다.

## 검증

- `python -m pytest -q`: 52 passed
- `python -m compileall -q app.py core database ui tests`: 통과
- SQLite DB 파일은 수정하지 않았습니다.
- Streamlit 패키지가 현재 검사 환경에 설치되어 있지 않아 브라우저 실행 검증은 수행하지 못했습니다.
