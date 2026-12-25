# RC107 – Precision editing (partial scope)
Base: RC106. No new dependencies.
- Caption wrapping uses Qt font metrics and user-selected frame width. Explicit newlines preserved; raw cues no longer reformatted for AI. Manual subtitle export and manual render use presentation copies. Batch render still uses its existing style. Qt/libass font metrics may differ; no exact parity claim. Very long captions fall back without truncation.
- Chinese precision preset chooses best available local Whisper model, Speech-First, precise alignment, gap verification, cache, optional installed SenseVoice report. Consensus rewriting remains explicit opt-in. Speech-First uses automatic beam 6.
- Casting row tooltip adds cue count and total time. Batch creation no longer silently reuses editor settings; corrected Turbo model identifier.
- compileall passed; focused RC105/106/107 tests: 8 passed. Additional casting/dubbing/video/older UI tests: 35 passed, 2 failed (RC102 expects obsolete tab navigation removed per user request). No Qt runtime, real model or full regression verification.
- Remaining: full intelligent casting, emotion editor, batch styling/mixer integration, advanced timeline, unified state, adaptive dubbing and resource optimization. This is not the complete proposed RC107 scope.
