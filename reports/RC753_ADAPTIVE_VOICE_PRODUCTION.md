# RC753 – Adaptive Voice Production

Base: RC752. Version: 18.0.6rc753.

## Defect and fix
libsndfile can report the available frame count of a truncated PCM16 WAV rather than the declared frame count. An audible but incomplete clip could therefore pass signal validation and be reused as a checkpoint. A test fixture declares 4,800 frames (200 ms at 24 kHz) but contains 2,400 (100 ms). RC753 checks the standard WAV header via Python wave against the available frames. The existing InvalidCueAudio path rejects truncated cache entries and regenerates only affected cues. Raw standard PCM16 WAV extent is also checked before fallback FFmpeg normalization (speed or sample rate changes). Cancellation is checked at entry and exit of decoded signal validation. No model, third-party dependency, retry budget or tempo policy changes.

## Evidence
Seven new test cases: valid clip, truncated audible clip, selective retry, checkpoint regeneration, persistent failure preserving output, two prefilter cases. Synthetic PCM and mocked synthesis, not model inference. Targeted regression: 202 passed in 18.61s. See rc753_regression.log. Command: PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 QT_QPA_PLATFORM=offscreen python -m pytest -q tests/test_rc753_adaptive_voice.py tests/*dub*.py tests/*fit*.py tests/*pcm*.py tests/test_rc723_cue_recovery.py tests/test_rc215_base_reuse.py tests/test_rc731_adaptive_voice.py tests/test_rc742_natural_voice.py tests/test_rc504_voice_integrity.py tests/test_rc423_clause_cache.py --disable-warnings

## Limits
Checks standard WAV PCM16 declared extent; not general container corruption, rewritten header, semantic completeness or arbitrary audio content integrity. No real TTS benchmark, full regression, Windows or portable runtime validation. Additional bounded header reads; no speedup claimed. Existing retry limits remain in effect.
