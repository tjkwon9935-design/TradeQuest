# UI refinements — 2026-12-09

## Changes
- Market filters (`전체`, `신규 거래`, `재주문`) now use rectangular buttons consistent with the app's other controls.
- Added vertical separation above the market price proposal CTA.
- Achievement dialog no longer renders an audio player or pixel celebration icon. A large, non-pixel vector illustration (`assets/hub/achievement.svg`) fills the space instead.
- Trade result hero now shows larger grade and product pixel illustrations.
- Trade result details use a two-column financial/performance layout and a full-width learning panel with more line and paragraph spacing.
- Shared score/progress gauges are thicker on both trade result and company growth views.
- Company profit trend uses a styled Plotly line/area chart. X-axis labels use the actual product and buyer, including reorder round when applicable.

## Preserved
- Game calculations, contract settlement, company growth, buyer relationships, reorder rules, database schema, and existing database contents were not intentionally changed.
