# RC311 – Unified System Optimization (engineering preview)

## Implemented scope
- Story: task-local immutable `DiscoveryFacts` shares raw repeated-subject and introduction evidence among the six existing passes. Each pass keeps its original attribution policies and stage-specific anchors. This is not yet a unified candidate-ranking engine or scene graph. Source/role output on the supplied DOCX exactly matches RC310; 587/2662 proposed human roles, 2075 unknown. No accuracy gain claimed. No LLM, no new dependencies.
- OCR: bounded, task-local exact-string caches for normalization, Han counts and similarity in `build_cues`. Sampling, confidence thresholds, recognition engine and raw checkpoints unchanged. In a repeated-observation test 999 identical comparisons become one. `hybrid_match` uses the existing interval index instead of assuming sorted, nonoverlapping OCR ends; preserves mutually unique matching and numeric guards. ASR timing never changed by this code.
- Speaker review: task-local 4096-entry LRU for normalized words in exact split candidate matching; preserves protection, timing, text and diarization logic. No change to the Sherpa model or gender classifier.
- Preview: cache identity includes ctime; refuse symlink root/entry for cache reads; use bounded payload and guarded eviction of only hash-shaped JSON entries. Old preview cache keys become cold. Metadata identity is not a cryptographic content guarantee; eviction is best-effort, not atomic across processes. Fixed the quota regression discovered in initial full suite (oversized entries are no longer written).
- Package version and portable version strings synchronized; no new dependencies. `main.py`, RC282-inherited dubbing methods, TTS engine, ASR extraction and media integrity source files checked byte-identical to RC310.

## Measured comparison
Same environment, median of 7 warm runs per version: story 637185 characters: 0.487006 s -> 0.400999 s, identical complete segment JSON hash and exact source text; TTS input matches non-whitespace source. Synthetic 30000 OCR observations: 0.193977 s -> 0.025110 s, identical 300 cue JSON hash. These are CPU microbenchmarks, not end-to-end OCR/ASR or Windows performance tests. Seeded differential test: 300 synthetic OCR sequences and 200 synthetic split cases, aggregate output hashes identical. See benchmark and parity reports. Reproduction scripts under scripts/. No user DOCX bundled.

## Backlog and limitations
- Full shared identity/alias registry and candidate ranking, scene graph and dialogue solver, multiline/nested quote handling, persistent subtype metadata and independently adjudicated 500-label accuracy benchmark remain open.
- ASR neural inference/VAD fusion, adaptive OCR sampling, Sherpa identity/gender quality, TTS inference acceleration, global CPU/RAM/model lifecycle optimization beyond prior implementation, real voice library tests, Preview/Timeline GUI modernization, subtitle removal, typography, mixer, encoding and music improvements remain open. No claim of comprehensive implementation or full-source audit of all tasks.
- Windows 11 GUI/DPI, live models (ASR/OCR/Sherpa/TTS/music), real audiobook audio, end-to-end latency/RAM measurements, actual portable build/install and offline acceptance not executed here. Source ZIP only. Full regression status in separate report.

## Final regression
Linux/offscreen full collected pytest suite on corrected source: 3097 passed, 7 skipped, 0 failed in 115.84 s. Initial run: 3095 passed, 7 skipped, 1 failed (preview quota; fixed and rerun). Eight new unit tests. AST parse 787 Python files, including reproduction scripts. Full suite passing here does not substitute for the Windows/live-model/portable acceptance above.
