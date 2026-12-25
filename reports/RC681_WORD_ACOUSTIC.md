# RC681 – Word-Level Acoustic Verification
- Uses cached source/model/config-matched Whisper words and validated speech spans in dialogue completion report when ASR resume is enabled.
- Reports tokens >=100 ms with zero overlap or positive overlap below 50%; invalid timestamps separately. Short tokens not classified as unsupported. Up to 40 examples of zero overlap.
- VAD is imperfect; no claims of transcription correctness, no modifications or new inference. Cached words are session-only and not necessarily identical to current subtitle text.
- Four new tests including 1000 randomized comparisons against direct interval overlap.
- Selected regression: 29 passed. Initial run: 23 passed, six TTS tests failed due to permission on default data directory; rerun with isolated VNVOICE_DATA_DIR passed.
- Linux/Python 3.13 test environment; GUI, models, video WER/CER and Windows not tested. No conflict winner selection or word-level persistent checkpoints implemented.
