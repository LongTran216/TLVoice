# RC378 – Unified Production Quality: WebVTT Integrity

Base: RC377. Standard VTT export escapes literal text and validates intervals and payloads; VTT import validates header/end timestamps and does not drop IDs merely prefixed by NOTE/STYLE/REGION. Empty markup-only imported cues are skipped. Standard export rejects blank cue text and internal blank lines rather than emit invalid blocks. Both standard and timed WebVTT writers publish via temporary same-directory files and os.replace; failure preserves an existing target. This does not provide a power-loss durability guarantee. Existing per-word evidence validation and line fallback remain intact. Editor still does not preserve imported word timing metadata. No forced alignment or syllable timing changes.

Verification on Linux Python 3.13.5:
- 32 selected tests passed (15 new cases), including literal payload roundtrip, cue ID handling, malformed headers/timestamps, rejected invalid payloads and simulated publication failure.
- Full pytest: 3521 passed, 7 skipped, 154.06 seconds, 0 failures.
- 875 Python files AST-parsed. VERIFY_ACTIVE_INSTALL.py --repair confirmed 18.0.6rc378. FFprobe recognized both plain and timed WebVTT as subtitle streams. Portable build name resolves to VNVoice_Studio_18_RC378 (name check only).
- Existing Python source changes restricted to video_tools.py, music_subtitles.py and package version; new regression tests. All other existing Python files byte-identical to RC377. No model/dependency changes; no modification to ASR, TTS, speaker identification or RC282 dubbing logic.

Not certified: target Windows 11/Python 3.11, GUI/DPI, actual portable binary and offline payload, real AI models, actual quality and cold/warm inference speed. PySide6, Faster-Whisper, VieNeu, Sherpa-ONNX and ONNX Runtime unavailable here. No claims of full production acceptance or inference speed gains. See rc378_acceptance_checklist.md for remaining gates and existing Windows validation commands. This is a source release, not a self-contained offline distribution.
