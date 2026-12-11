# TradeQuest v6 — Company Growth UI Redesign

> 이 문서는 UI 개편 당시의 디자인 기록입니다. 회사 승급 기준과 표시 수치는 `BALANCE_UPDATE_20261210.md`의 최신 값을 사용합니다.

Date: 2026-12-09

## Goal

Rework the entire Company Growth page to match TradeQuest's game-hub visual direction: Ice White / Sky Blue / Mint Teal / Ocean Navy / Sunshine / Coral palette, accessible system typography, clear game-like navigation, and pixel-art iconography. Keep the game rules, costs, rank requirements, DB schema, and save data unchanged.

## Page structure

1. Company Development HQ hero with current rank emblem, month, completed trades, reputation, and cumulative net profit.
2. Monthly operating cost panel with rent, office operations, sales salary, logistics salary, and expected monthly total.
3. Five custom game-style section buttons instead of the default Streamlit tab strip:
   - Staff & Facilities
   - Company Journey
   - Buyer Network
   - Product Research
   - Management Strategy
4. Only the selected section is rendered.

## Section redesigns

### Staff & Facilities
- Sales and logistics upgrades are presented as two illustrated staff cards.
- Cards show current/max level, segmented level progress, current effect, next-level effect, upgrade cost, and available company funds.
- Purchase buttons retain existing `repo.purchase_upgrade()` behavior.
- A reminder explains that staff salaries are included in monthly fixed costs.

### Company Journey
- Four rank stages use their existing pixel-art rank emblems.
- Completed, current, and locked stages have distinct treatments.
- Next-rank progress shows completed trades, company reputation, and cumulative net profit.
- Rank requirements are read dynamically from `core/growth.py`; current thresholds are documented in `BALANCE_UPDATE_20261210.md`.
- Current sales/logistics capabilities are shown beneath the roadmap.

### Buyer Network
- Existing 18 buyers are grouped by required company rank (six per tier).
- Each buyer card shows its own pixel-art emblem, product icon, product/market, relationship score, completed trade count, unlock state, and current offer/recovery/reorder state.
- Locked tiers remain visible as future goals.

### Product Research
- Four mastery categories use their existing product pixel icons.
- Cards show mastery level, experience, progress toward the next threshold, and remaining EXP.

### Management Strategy
- The current policy is summarized above the options.
- All five policy cards show their actual operational effects as badges (procurement, shipping, quality, delivery, customer score, proposal probability, relationship bonus).
- Existing monthly policy-change restriction and repository action are preserved.

## Files changed

- `ui/dashboard.py`
- `ui/growth_view.py`
- `assets/style.css`

## Verification

- Python compilation: passed.
- Existing automated test suite: 60 passed.
- Manual mocked-render smoke test: all five page sections rendered without runtime errors at company ranks Lv.1 and Lv.4.
- Buyer list count: 18, with three rank tiers.
- Policy effect labels checked against the current `COMPANY_POLICIES` configuration.
- The test and mocked-render DBs used temporary paths; the project's included save DB was not used for these checks.
- The execution environment did not have Streamlit installed, so a real browser rendering / visual screenshot check was not possible. Run locally with Streamlit to confirm the final appearance at the target desktop resolution.

No game calculations or database schema were intentionally changed.
