# RC156 validation

Base: VNVoice_18_RC155_Foreground_Adaptive_Dubbing_Source.zip.

Selected regression command:

```
PYTHONPATH=src pytest -q tests/test_rc14*.py tests/test_rc15*.py tests/test_adaptive_asr_141.py tests/test_asr_stage_resume.py tests/test_asr_gap_recovery.py tests/test_asr_sensitivity93.py tests/test_rc94_speech_first.py tests/test_rc137_resource_director.py tests/test_rc116_dubbing_safety.py tests/test_subtitle_dubbing_duration83.py --disable-warnings
```

Result: 186 passed in 6.07s. Includes actual FFmpeg audio fitting with synthetic audio, mocked inference entrypoint, adaptive fallback, resource policy, cache, foreground, quality gate. No model-real ASR benchmark or Windows GUI verification. Faster-Whisper, CTranslate2, Sherpa, PySide6 absent from validation environment. Not a complete release acceptance. No new dependencies.
