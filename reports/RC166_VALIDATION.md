# RC166 validation
- Baseline: RC165 source ZIP.
- Command: `PYTHONPATH=src pytest -q tests/test_rc16*.py tests/test_rc15{0,1,2,3,4,5,6,7,8,9}*.py`
- Result: 143 passed in 6.65s on Linux; six new tests.
- New tests use WAV fixtures, mocked ASR and mocked memory/worker restart; book integration uses existing mock TTS and actual pipeline. No live VieNeu/Whisper, Windows GUI or portable validation; full suite not run.
- Python compileall and ZIP integrity checked before delivery.
