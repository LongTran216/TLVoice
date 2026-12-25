# RC31 — Recognition & Translation Workspace
Base: RC30 Advanced Panel Hotfix. No new dependencies, no changes to recognition or translation algorithms.

- Primary actions remain visually prominent; secondary buttons use compact palette-based styling. Action strips use one QBoxLayout with a direction switch, not widget reparenting. Single column when narrow.
- ASR model management is collapsed initially. Refresh checks file presence and language compatibility only. The separate ONNX installer can perform a silence inference probe; neither is a speech-accuracy benchmark.
- Whisper-only advanced rows hidden for ONNX, checkpoint control retained. HY-MT context and glossary hidden for Gemini and collapsed by default for HY-MT. Existing values retained while switching.
- Speaker controls use compact action strips. Document OCR and hard subtitle removal unchanged. Soft-subtitle extraction retained.
- Regression pass 1: 789 passed, 3 failed, 1 skipped. Two failures asserted removed Hybrid GUI hooks; tests changed to assert their absence, while retaining export, fusion helper and preview tests. Third was missing CREATE_NO_WINDOW flag in Poppler setup; fixed. All 15 relevant tests passed after corrections.
- 25 targeted tests passed (includes 3 new source-contract checks). Qt geometry script extended to check model switching using mocked readiness, independent disclosure and translation modes. Native Qt script not executed (PySide6 unavailable here); no Windows visual or actual inference acceptance. Existing release backlog retained.

Final regression: 792 passed, 1 skipped in 38.93s
