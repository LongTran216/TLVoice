# RC689 – Intelligent Workspace Simplification
- Task center: batch create/resume/inspect grouped under one menu, refresh stays direct.
- Role commands: cast and approve disabled when table has no roles; listen and next require visible valid selected row. Recheck on rows inserted/removed, reset and filters. Existing busy parent controls retained.
- No ASR/TTS changes. No new models.
- Updated two existing source-contract tests to reflect changed UI and exercised callback with mocked Qt objects.
- Selected regression: 25 passed, 1 skipped (PySide6 unavailable). No Windows DPI/real GUI or full suite verification.
- Tradeoff: batch actions now require opening menu; no functionality removed.
