# BGM Toggle Visibility Fix — 2026-12-11

## Issue
The global BGM component was mounted once at the app root to preserve playback across Streamlit reruns. In title-screen mode, its fixed position was still in the lower-left area occupied by the title menu panel, so the toggle was rendered underneath the opaque menu and appeared to have disappeared.

## Changes
- Kept exactly one global BGM component mount in `app.py`.
- Moved the title-screen BGM toggle to the upper-right open sky area (`top: 18px`, `right: 24px`).
- Raised stacking order and explicitly kept the wrapper and iframe visible and interactive.
- Kept the in-game HUD placement unchanged.
- Corrected the OFF state label so clicking the toggle off always displays `OFF` rather than a stale resume message.

## Verification
- Python compileall passed.
- pytest: 109 passed.
- Existing title, new game, continue, BGM component, audio MP3 and game systems remain packaged.
- A full interactive Streamlit browser click test was not performed in this environment; please verify locally after launch.
