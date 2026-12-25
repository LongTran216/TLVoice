# RC746 — Comprehensive System Recovery

Base: RC745. Target version: 18.0.6rc746.

## Changes
- Configure subprocess PYTHONPATH to the local source and initialize an isolated temporary data profile when pytest has no explicit VNVOICE_DATA_DIR. Explicit profiles remain caller-controlled.
- Add regression checks for child imports and profile/database consistency.
- Correct missing CREATE_NO_WINDOW flag in tts_precision_benchmark.py.
- Repair incomplete test fixtures (including a real synthetic reference WAV); update historical static UI assertions to current wiring and retained behavior, rather than reverting compact layouts.
- Accept either of two specific audio-mutation rejection messages in the existing integrity test; runtime integrity protection remains unchanged.

## Evidence
- First full run on fixed RC746: 6053 passed, 11 failed, 12 skipped (256.92 s).
- Targeted recheck after repairs: 41 passed, 1 skipped (4.36 s).
- Final full run on unchanged repaired code: 6064 passed, 12 skipped, 0 failures (244.86 s).
- Command: PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 QT_QPA_PLATFORM=offscreen python -m pytest -q --disable-warnings
- Logs: rc746_initial_full.log, rc746_repair.log, rc746_full_regression.log, rc746_isolated_profile.log, rc746_recent_regression.log.

## Release limitations
Linux/Python 3.13 environment; PySide6 and actual ASR/TTS/diarization models unavailable. Full pytest execution is not full Windows/AI acceptance. GUI/DPI and real model benchmarks and complete portable runtime remain unverified. No new models or dependencies introduced. Historical static layout tests are not visual GUI verification. The 12 skipped cases are not passes. This is a source release candidate, not certified production.
