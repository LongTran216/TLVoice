# RC688 – Unified Workspace Design System

Migrated eleven command groups in voice library (2), batch TTS (1), story director (2), subtitle removal (2), Whisper/Sherpa model management (2), and cache audit (2) to existing responsive command bar. Mixed input rows remain separate. Callback routes preserved; no business logic removed. Shortened a few captions and placed character deletion last. No model changes.

Regression: 19 passed, 1 skipped (Qt geometry requires PySide6), 1.50 seconds. Tests include AST checks and previous RC684–687 tests. No Windows DPI or full suite verification. Existing command bar implementation unchanged; this is a migration, not a complete design system.
