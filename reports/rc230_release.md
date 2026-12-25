# RC230 – Production Optimization

Base: RC229. Version: 18.0.6rc230. Source candidate only.

## Changes
- Shared best-effort link guard checks ancestors using lstat and Windows FILE_ATTRIBUTE_REPARSE_POINT, compatible with Python 3.11 (no reliance on Path.is_junction). Cache eviction and evidence locks use it; access errors fail closed. Not an atomic filesystem sandbox; concurrent path replacement remains a limitation. Reparse-point tests simulate Windows attributes on Linux.
- Storage quota rejects bool, preventing accidental zero-quota cleanup.
- Audiobook memory-pause retry requires a captured source signature and checks cancellation immediately before retry. Existing resume limits, model settings and cache policies unchanged. The prior positive mocked test now creates a real source file.
- No new dependencies or AI engine changes.

## Verification
- Linux Python 3.13.5: 33 targeted tests passed (overlap with expanded regression); 98 expanded selected tests passed. See logs. Full pytest attempted with continue-on-collection-errors; stopped around 27% under execution time limit, no final verdict. Partial log is not a pass certificate.
- Windows 11, Python 3.11, native junction behavior, GUI/PySide6, DPI, AI model quality and real end-to-end speed, Portable Offline not verified. No percentage speed/accuracy claim.

## Remaining gates
- Full regression and target platform acceptance; benchmark ASR/TTS/speaker accuracy and performance using real samples.
- Adaptive CPU/RAM across tasks, model reuse, cache management beyond recognition evidence, manual library scan and reconciliation off GUI thread, workflow ETA, more robust audiobook recovery.
- Build and verify complete offline payload on target OS; this ZIP is source, not portable binaries/models.
- On Windows after installation: `VERIFY_PRODUCTION.bat --output reports\rc230_windows --tests --models --speech "D:\sample.wav"` (choose real speech WAV and unused report folder). Review acceptance.json and logs. Smoke checks do not certify quality or DPI. Run VERIFY_DPI.bat and portable acceptance separately.
