# RC169 validation
Base: RC168. Linux environment; Python 3.13 (target Windows/Python 3.11 not verified).
Command: PYTHONPATH=src pytest -q tests/test_rc1[3456]*.py tests/test_pipeline*.py
Result: 298 passed in 12.73s. 4 new cache tests. Actual WAV file and FFmpeg merge, mocked TTS and model profile. Includes cross-document cache hit, forced regeneration, profile separation, corruption, quota and legacy fallback.
Full suite attempted, stopped after >32% due to execution limit; no full-suite acceptance. Real model, Windows GUI and portable execution not verified. No mandatory dependencies added.
