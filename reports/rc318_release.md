# RC318 – Adaptive Recognition & Workflow Intelligence (limited candidate)
Base RC317. No new dependencies or models. Actual scope:
- ASR gap discovery validates intervals before sorting, preventing unordered NaN entries from hiding uncovered speech intervals. Invalid timing rows are ignored only for coverage calculation, not deleted from source results.
- Coverage audit reuses validated normalized evidence signatures per gap when comparing multiple views. No inference calls intentionally removed and no acceptance threshold changed.
- OCR timing refinement caches exact text normalization (4096 entries, task local), ignores recursively malformed optional checkpoint JSON and recomputes. No timing rule change.
- Speaker diagnostics skip cross-speaker overlap sweep when only one speaker has positive support. Union duration, ranking, strength and ambiguity remain unchanged. No change to Sherpa inference, clustering or gender assignment.

Verification: 39 targeted tests passed; expanded 172 selected tests passed in 6.70 s (overlapping groups, not additive). Three new regression tests. 800 Python files parsed. Synthetic speaker diagnostics benchmark (1000 cues, 20000 turns, one speaker, median 5 repetitions): RC317 0.061160818 s; RC318 0.042780188 s, identical assessments. Not a native model or end-to-end benchmark. No independent ASR/OCR accuracy data or Windows GUI verification. Full pytest not rerun. Dubbing RC282 inherited methods, TTS, story, UI and media processing untouched; local AI remains hidden.

Remaining: prior RC317 backlog retained, actual ASR/OCR/Sherpa/VieNeu-TTS inference benchmarks and accuracy, global story solver and independently reviewed labels, resource scheduling, workspace/typography/audio mixer, encoder/recovery, full regression, Windows DPI and Portable Offline. No claim of complete RC318 planned scope or production readiness.
