# 18.0.6rc10 — Recognition workspace and optional model safety
Base: 18.0.6rc9 Mastering & Inspector Safety source ZIP.

- Recognition sections ASR, OCR/Hybrid, speaker, translation and diagnostics use the source-panel style; persisted independent toggle state. ASR opens by default. Compact label/control grids and custom checkmark controls; speaker count and engine disabled in gender-only mode; retry selected/unknown enabled only for gender-only mode.
- Optional verifier choices disabled when their local weights are missing or source language is unsupported. Refresh button and pre-enqueue refresh. Worker resolves again after language detection. Missing/incompatible optional model falls back to two Whisper configurations with logged/progress warning; explicit primary-model requirements remain. If model disappears before independent verification, no fallback result is written under the independent checkpoint key. Other inference errors remain explicit.
- OCR Server path only selected for RapidOCR. No dependencies added.
- Linux targeted tests: see test output below. Engine calls simulated in missing verifier regression; no claim of improved CER. Qt/PySide6 unavailable, so visual smoke checks not run. Added collapse/expand arrow and horizontal overflow checks to VERIFY_WORKSPACE. Windows DPI, actual inference, full regression, and all incomplete rc9 gates remain open. Source ZIP, not a built offline portable.
...................................................                      [100%]
51 passed in 1.60s
