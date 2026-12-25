# RC433 – Legacy Engine Consolidation

Active video diarization accepts only Sherpa-ONNX, with explicit rejection before model load for retired engine IDs. Removed SpeechBrain and Pyannote inference from speaker_worker, probes and automatic fallback. Current INSTALL_MODELS.bat downloader no longer offers those repositories. Existing Sherpa segmentation uses a Pyannote-derived ONNX architecture, which remains supported; no pyannote.audio runtime required for that configuration. Existing function signatures retained for compatibility with callers. Historical scripts and conservative dependency/cache audit protections retained; no packages or models removed from user systems. No change to ASR, TTS, narrative attribution or translation. No Windows, GUI, real model, full-suite or RAM acceptance performed. Old tests that required legacy engines now test retirement and no fallback instead.

Validation: 400 selected regression tests passed; 971 Python files parsed successfully.
