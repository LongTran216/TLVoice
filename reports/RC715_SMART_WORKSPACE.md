# RC715 – Smart Workspace Intelligence

Base: RC714. Scope: subtitle completion chooser, not a global GUI redesign.

- Capability filtering before recommendation: local ASR, explicit source language, content type and linked translation (full content review).
- Manual recovery, audit, export guard, pending review/cancel preserved. No automatic configuration change or inference.
- No arbitrary first-action fallback; blocked pending collection takes priority over other recommendations.
- Primary button uses actual action name; setup reasons are shown; tooltip line break corrected.
- 87 passed, 1 skipped across 19 targeted test files (7 new cases). No PySide6 installed in test environment; actual Qt rendering/Windows DPI unverified. No real AI benchmark. Full suite not run.
- No new dependencies or models. Source ZIP only.
