# RC743 – Unified Professional Workspace

Baseline: RC742. Manual editing lock consistency: existing Timeline lock action now also updates table edit triggers, read-only text/time fields, and enabled state of save and position buttons. Unlock restores original table triggers. Direct manual save and position handlers reject locked requests before accessing cue data. No new lock action or dependencies. Focus is requested only with a selected cue. Global subtitle styling and automated processing are not newly locked by this release.

Validation: 80 passed, 3 skipped (PySide6 unavailable), 7.96 seconds; seven new headless cases. Existing Qt runtime and Windows DPI layout not verified; no complete workspace redesign or AI benchmark. Source-only ZIP. No new model.
