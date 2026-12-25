# RC123 – Independent Recall Verification

- Unresolved valid Whisper candidates are retained for independent verification.
- Automatically select installed Paraformer-zh then SenseVoice for Chinese; use compatible SenseVoice for other supported languages. Explicit engine selection remains respected.
- Release Whisper before loading Sherpa recognizer; no downloads or new dependencies.
- Require normalized full-window text agreement and valid non-overlapping Whisper intervals before accepting candidates. Preserve existing cues.
- Record independent engine, checked/recovered counts and unresolved windows.
- 29 focused tests passed, including 4 new tests; recognition uses mocks.
- No real model inference, Windows GUI test, complete regression or CER/WER benchmark.
- No independent recovery when all Whisper views are empty; source separation, stereo, per-window checkpoint, within-cue omissions, timeline and dubbing backlog remain open.
- Independent runtime errors propagate rather than silently claiming success.
