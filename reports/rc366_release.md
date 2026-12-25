# RC366 — Smart Recovery Performance

Baseline: RC365 source ZIP. Main change: avoid unconditional per-window deep ASR for bulk gap recovery. No new models or dependencies. Windows 11 CPU-only / RAM 16 GB remains the target, not yet verified in this environment.

## Implemented
- Bulk recovery dialog selects Fast, Balanced (preselected), Deep. Fast uses initial packed ASR only; Balanced also retries packed and runs bounded grouped real-context residual inference, maximum 12 new calls / 60 seconds of input context. Deep allows 32 new calls / 120 seconds, plus optional independent engine if configured. The initial packed passes are NOT included in these caps. No hard wall-clock timeout during model inference.
- Real-context grouping: merge targets separated by at most 1200 ms, no clip longer than 25 seconds; target ranges remain separate. Balanced residual calls use beam 3–6, prioritizing groups with more uncovered audio. Exact digital silence skipped. Context may contain existing subtitles, but proposal projection only accepts valid target timing or complete confident words. No auto insertion.
- Music/mixed bulk review uses grouped contiguous primary recognition, then optional residual filtering. No speech-only VAD gate. Fast and Balanced share max 12 new calls / 60 seconds; Deep allows 32 / 120. Primary and optional filter cache stages are separate. Primary pass gets first use of budget; deferred alternate work can resume. Automatic original-audio verification after vocal ASR uses Balanced grouped review. Single selected gap retains legacy behavior.
- Packed and deep reports include actual new call counts, elapsed seconds, remaining windows; deep/music report input audio and deferred work. Cache stages for primary packed/music are shared across modes within RC366; deep stage keys distinguish beam policy. Added eviction patterns. Global version-dependent checkpoint key intentionally retained (RC365 cache may be rebuilt).

## Reproducible structural benchmark
`PYTHONPATH=src python reports/rc366_benchmark.py` (or point PYTHONPATH to the exact RC365 source to compare). Fake model returns empty; real generated PCM; this is not a throughput or recall measurement. See rc366_benchmark.jsonl. With 65 x 500 ms regions at 600 ms spacing, RC365 deep pass makes 65 calls / 110.5 s input, RC366 Balanced 2 calls / 41.2 s input, covers all 65 targets. At 2700 ms spacing, RC365 65 calls / 110.5 s, RC366 Balanced 12 calls / 20.4 s, 53 deferred; 65 remain unresolved because the fake model returns no text. Deferral is not successful transcription.

## Known limits
No new independent classifier for speech/music, no automatic detection of content type, no forced lyric alignment. Music alternate filtering still operates per residual target within a shared budget. No reduction in actual word-timestamp computations or inference kernel speed. No true Whisper/Sherpa/Demucs model benchmark, GUI/DPI Windows acceptance, or built Portable Offline. Group size and budgets are engineering choices, not tuned on real user media. Grouped context may produce ambiguous rows which are rejected rather than guessed. Budget can defer short or dispersed regions; re-run with checkpoint enabled or explicitly select a region. Deep may still be slower than primary recognition. No guarantee of recall parity.

## Verification
- Final code: 96 selected regression tests passed in 5.96 s (7 new RC366 cases); full pytest: 3429 passed, 7 skipped, 0 failed in 153.98 s. Linux host, real PCM fixtures and fake ASR. PySide6, faster-whisper, sherpa-onnx and onnxruntime not installed; do not infer real AI/GUI acceptance from unit tests.
- VERIFY_ACTIVE_INSTALL.py --repair confirmed source and active import 18.0.6rc366.
- Six protected modules are byte-identical to RC365: subtitle_dubbing, engine, subtitle_ai, autonomous, production_emotion, tts_idle. No dependency change.
