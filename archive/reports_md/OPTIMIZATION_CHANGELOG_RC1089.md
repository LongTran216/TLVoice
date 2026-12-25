# VNVoice Balanced Optimization — Change Log

Base archive: `VNVoice_RC1089_Original_VieNeu_TTS_Audit(1).zip` (embedded source version `18.0.268rc1086`).

## Added
- Read-only resource/runtime snapshot in `src/vnvoice/runtime_diagnostics.py`.
- CLI entry point `vnvoice-runtime-diagnostics`.
- `RUNTIME_DIAGNOSTICS.bat`.
- `RUN_BALANCED.bat`.
- Diagnostics tests in `tests/test_rc1089_runtime_diagnostics.py`.
- Full audit and target-machine acceptance checklist in `docs/OPTIMIZATION_REPORT_RC1089_BALANCED.md`.

## Preserved
- Original package version and dependency pins.
- Existing VieNeu/Piper/Whisper/OCR/video engine choices.
- Existing task orchestration, model locks, leases, checkpoint/recovery, and specialized caches.
- Historical tests and reports.

## Validation
- 161 selected regression tests passed.
- Source compileall passed.
- Full suite and Windows hardware inference remain unverified due environment/runtime constraints; see audit report.
