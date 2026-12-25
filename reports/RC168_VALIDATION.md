# RC168 validation

Base: RC167 source archive.
Environment: Linux, Python, FFmpeg; TTS and RAM growth tests use simulated engine/telemetry. Not Windows acceptance.

Command: PYTHONPATH=src python -m pytest -q tests/test_rc1{54,55,56,57,58,59,60,61,62,63,64,65,66,67,68}*.py tests/test_pipeline*.py --disable-warnings

Result: 138 passed in 7.24s. Six new tests: guard warmup/pressure streak, sufficient RAM, missing telemetry, checkpoint pause/resume, source mutation prevention, avoiding repeated signal checks on edited cache. Existing groups include actual FFmpeg and isolated worker checkpoint reuse. Full suite not run; actual VieNeu-TTS, Whisper and Windows GUI/portable not tested.
