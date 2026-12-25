# RC687 – Unified Compact Toolbars

Base: RC686. 10 additional compact command groups across recognition, speaker review, translation/API and export. The existing four groups remain. Distinct handlers are retained, not merged by label. The global cancellation and dedicated speaker cancellation have different scopes; retained. Mixed input, checkbox and disclosure layouts remain separate. Explicitly hidden controls are excluded on reflow; implicit hiding by a parent is not treated as removal. Two historical source-contract assertions updated to match the new layout.

Validation: 29 passed, 1 skipped (PySide6 unavailable), selected tests only. No Windows DPI or visual verification. No ASR/TTS changes or benchmark. The standalone Python environment emitted an unrelated artifact_tool warmup warning; pytest exited 0. No claim of entire app redesign.
