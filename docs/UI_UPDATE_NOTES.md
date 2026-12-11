# TradeQuest v6 UI update notes

Date: 2026-12-09

## Purpose

Update the current TradeQuest v6 interface to more closely follow the supplied Market Exploration and Active Trade / Event reference screenshots, while improving Korean text readability and accessibility.

## Reference layout retained

- Fixed left navigation rail with the existing application sections and icon assets.
- Horizontal top HUD for month, funds, reputation, completed trades, and active-trade status.
- Market screen: three-column illustrated opportunity tiles on the left and the selected offer / price proposal panel on the right.
- Active trade screen: compact contract summary and four-step progress list on the left; event banner and side-by-side decision cards on the right.
- Existing game logic, data, page routing, contract progression, and persistence are retained.

## Changes

### `assets/style.css`

- Removed remote web-font imports for Galmuri and Pretendard.
- Replaced display/body typography with a system sans-serif stack:
  - `system-ui`, `-apple-system`, `BlinkMacSystemFont`, `Segoe UI`
  - `Malgun Gothic` for Windows Korean UI
  - `Apple SD Gothic Neo` for macOS Korean UI
  - `Noto Sans KR` / `Noto Sans CJK KR` as Linux and CJK fallbacks
- Applied a consistent font family to headings, body copy, controls, and labels.
- Increased minimum text sizing and line height for readability.
- Improved focus-visible outlines, button hit areas, contrast, and reduced-motion handling.
- Refined the HUD, navigation rail, market tiles, detail cards, active-trade event banner, and decision cards to match the supplied references.

### `ui/market.py`

- Kept the current opportunity data and quote logic.
- Added clear layout containers around the left opportunity board and right proposal-detail panel.
- Retained the current three-column tile layout, filters, product illustrations, buyer details, relationship badges, pricing, and contract probability.
- Added an illustrated empty state when the selected filter has no available offers.

### `ui/deal.py`

- Kept the existing trade decision and settlement logic.
- Added consistent spacing between the left contract summary and right decision area, and between supplier, shipping, and event choice cards.

### `ui/dashboard.py`

- Applied the same system-font stack to the Plotly profit chart.

## Data preservation

- `data/tradequest_v6.db` was not modified by this UI update.
- Existing company data, contracts, ledger entries, buyer relationships, and migration records are included unchanged from the uploaded ZIP.
- No new products, buyers, events, or database tables were added.

## Verification

- `python -m pytest -q`: 30 tests passed.
- `python -m compileall -q app.py core database ui`: passed.
- SQLite `PRAGMA integrity_check`: `ok`.
- Database row counts at packaging time: 1 company, 4 contracts, 3 ledger rows, 9 buyer relationships, plus the existing schema/migration tables.
- Browser rendering was not executed in this environment because Streamlit is not installed here. Run the updated project locally with `streamlit run app.py` and check both reference screens at 1600×900 or 1728×800.
