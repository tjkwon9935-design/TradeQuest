# BGM HUD Placement Fix — 2026-12-11

## What changed
- The gameplay BGM component is now rendered inline in the same Streamlit HUD row as the notification bell, immediately after it.
- The old fixed viewport positioning for the gameplay BGM button was removed; this prevents the iframe from drifting away from its reserved column or landing outside the clickable HUD area.
- HUD column weights were rebalanced: the brand column was narrowed and the notification/BGM columns widened. This moves the bell left to make room for the BGM control.
- Responsive CSS keeps the brand on its own row on narrow screens while the bell and BGM remain adjacent on the next row.
- The BGM component keeps its stable key and stable HUD column location throughout gameplay reruns/page navigation.
- The title-screen BGM remains positioned in the open upper-right area of the title artwork.
- The audio file, loop behavior, on/off interaction, stored enabled state and playback-position restoration are unchanged.

## Validation
- 111 automated tests passed.
- Python compile check passed.
- ZIP integrity checked after packaging.
- Actual Streamlit browser click testing was not available in the build environment; verify bell and BGM clicks locally after updating.
