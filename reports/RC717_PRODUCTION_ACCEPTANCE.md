# RC717 – Production Acceptance (scoped validation)

Base: RC716. Existing production acceptance verifier now validates JUnit root and each suite independently, preventing cancelling count errors across suites; removes stale evidence before revalidation. Four new tests. No runtime/model changes or new dependencies. Version 18.0.6rc717.

Regression command: `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 QT_QPA_PLATFORM=offscreen python -m pytest -q tests/test_rc70*.py tests/test_rc71*.py tests/*acceptance*.py --disable-warnings` (pytest deduplicates file paths). Result: 174 passed in 9.26s. Linux Python 3.13.5. See rc717_regression.log.

Not certified: full suite, Windows 11 Python 3.11, DPI, real model quality/performance. PySide6, faster-whisper, Sherpa ONNX, VieNeu and onnxruntime not installed in test environment. FFmpeg present. No claim of end-to-end model quality. Source release only.

Windows target validation: `VERIFY_PRODUCTION.bat --output acceptance_rc717 --tests --test-shard-size 25` (fresh output folder). To add opt-in local model smoke: `--models --speech path-to-real-speech.wav`. These probes do not certify semantic quality.
