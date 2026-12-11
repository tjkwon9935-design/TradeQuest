# Notification bell icon size update

- Rebuilt the existing 32x32 bell pixel art as a crisp-edge SVG from its original pixel grid. This preserves the artwork without blurry raster enlargement and scales cleanly at high display density.
- Increased the displayed bell image to 3.5rem, matching the 3.5rem inline size used by the TradeQuest globe logo.
- Enlarged the transparent clickable area to 3.75rem and slightly widened the HUD column to prevent clipping.
- Kept the unread-count badge attached to the bell’s top-right corner.
- No database, business logic, or notification behavior was changed.
