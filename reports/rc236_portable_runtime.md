# RC236 — Portable Runtime Acceptance

- Base: RC236 Regression Verified; version unchanged. No new dependency.
- Added real packaged EXE model-smoke dispatch and sequential acceptance runner with isolated profiles, temporary media, JSON evidence, timeout and SHA-256 of EXE and input WAV. Shared smoke implementation validates TTS waveform and ASR/Sherpa timestamps. No quality or performance claims from smoke.
- Disabled third-party pytest plugin autoload for source acceptance. Fixed nondeterministic CPU-profile test by separating RAM telemetry from CPU topology and added explicit memory pressure coverage. No runtime CPU policy change.
- Selected tests: 79 passed. Includes real FFmpeg media conversion with mocked AI engines; not real inference.
- Final Linux/Python 3.13.5 regression: 406 test files, 21 groups, 2541 passed, 0 failures/errors, 7 skipped (6 Qt-related, including one module collection skip, and 1 Windows Job Object). All groups exit 0. The source fingerprint is recorded in the evidence summary. Prior regression evidence in rc236_regression_evidence applies to the earlier source fingerprint only.
- Python bytecode compilation passed.
- Remaining external gates: Windows 11/Python 3.11, PySide6 and physical DPI, real Job Objects, actual CPU model inference and benchmark, building and running Portable EXE with network disconnected. New EXE worker has not been built/run on Windows here. No certification claimed. Instructions: portable_build/README_PORTABLE_VI.md.

Evidence: `rc236_portable_runtime_evidence/summary.json` and 21 JUnit/log pairs.
