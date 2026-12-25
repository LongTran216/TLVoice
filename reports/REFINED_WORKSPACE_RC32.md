# RC32 — Refined Recognition & Translation Workspace
Base: RC31 source ZIP. Scope: recognition/translation page only; no AI algorithm or dependency changes.

- Center a maximum 860 logical-pixel content column (actual width shrinks with window).
- Pair source language/quality, speaker count/engine, translation languages and Gemini model/style. Each pair uses a stable QBoxLayout that changes direction only. Preserve field contents and signals.
- Use restrained teal primary actions, theme-specific secondary controls and cards, compact field padding and focus/disabled styles. Support Dark, Light and Creative themes.
- Place translation actions before secondary settings, pair API/prompt toggles and hide Gemini-specific groups for HY-MT.
- Preserve ASR/translation handlers, checkpoint settings, all retained RC31 functionality and installation scripts.
- Update prior static layout assertions for the new structure, add dedicated static tests and extend opt-in workspace geometry script.

Verification: targeted tests, compileall and full suite. Full results in REFINED_WORKSPACE_RC32_TESTS.txt. No PySide6 in this environment, so native GUI/DPI and model inference not tested; run VERIFY_WORKSPACE.bat / VERIFY_DPI.bat on Windows. No claims of exact rendered appearance. Other backlog remains unchanged.
