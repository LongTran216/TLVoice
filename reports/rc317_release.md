# RC317 – Deep Workflow Intelligence (shared evidence safety candidate)
Base RC316. Actual scope: shared PCM preparation and optional ASR/Sherpa cache recovery; no new AI model or dependency. All dubbing/voice/editor/story engines unchanged. AI local remains hidden.

## Changes
- Decode cache miss into a private staging directory; recheck cancellation and source signature before atomic replacement of target. Protect existing output on detected mutation/cancellation before publication. The optional PCM cache signature also includes ctime, where the OS reports changes; old cache keys are intentionally invalidated. Windows ctime semantics differ; not a cryptographic guarantee or atomic filesystem snapshot.
- Skip linked PCM cache directories (including detectable Windows reparse points); avoid storing through linked paths. Best-effort guard, not a race-free filesystem sandbox.
- Treat recursive/malformed JSON and overflow in optional ASR stage/evidence and Sherpa result reads as cache misses. Recompute instead of failing solely because of malformed evidence. No change to inference logic.

## Verification
- 7 new parameterized cases; 28 targeted tests passed, 245 selected regression tests passed in 12.48 s (overlap, not additive). Includes RC290–317, shared PCM, evidence process, eviction. Full pytest not rerun.
- Native FFmpeg benchmark, synthetic 60-second AAC, three sequential PCM preparation calls, 3 repetitions. Median uncached 0.875796 s, shared cache 0.314086 s. Two cache hits out of three; all six outputs per repetition SHA256-identical. Existing shared cache was already available in RC316: this measures workflow reuse vs bypass within RC317, NOT a release-over-release speedup. No actual ASR, emotion inference or Sherpa model invoked.
- No changes to RC282 inherited dubbing methods, native TTS, recognition or OCR algorithms. No direct Windows GUI, DPI, actual models or Portable Offline testing. No claim of improved end-to-end AI speed, accuracy or RAM.

## Remaining
Full regression; unified scheduling/workflow integration, native model end-to-end benchmark, ASR/OCR/Sherpa accuracy, TTS throughput, story registry and scene solver with 500 independently reviewed labels, Inspector/typography/Preview and Audio Mixer, encoder/recovery, Windows 11 and Portable Offline acceptance. RC317 is a limited candidate rather than complete Deep Workflow Intelligence. Prior backlog retained.
