# RC551 – Precision Point Recognition

Based on RC550. The explicit timeline point action previously invoked the general recovery worker, which prepared a complete decoded PCM file (and, with checkpointing, could hash the entire source). The dialogue-only point action now dispatches a dedicated worker. Music and bulk recovery remain on their previous paths.

- FFprobe eligibility check, bounded FFmpeg input seek with 1s preroll and sample-based trim; exact requested sample count required. Unknown format/timing, failed seek, short read or unavailable local path falls back to legacy full-source decode. Explicit source damage is not ignored. Source signature checked before and after work. Metadata and sample count do not prove timestamp fidelity for arbitrary discontinuous media.
- No VAD gating of the primary pass, preserving short/quiet utterances. Exact digital zero bypasses model initialization. Reuses existing Whisper model manager and manual beam setting. At most two ASR calls: alternate acoustic view if primary returns empty, otherwise one VAD-supported uncovered island of at least 350 ms (at most 6s), separated from existing hypotheses by 120 ms. No replacement of primary text. Extra candidates are marked for separate listening and excluded from bulk selection. No new models or packages.
- Keeps original absolute timeline offsets, existing approval/overlap/lock guard, original-language restriction and cancellation. Review reports decode route, PCM length, ASR attempt count and measured elapsed time.

## Measured checks
- Real FFmpeg: 20s PCM WAV, random sample signal, exact equality for 12.345–14.789s.
- Real FFmpeg: generated 180s AAC in MP4, 48 kHz white noise, 6s region at 123.456s. Full PCM preparation 0.381935s; point preparation 0.204662s (single run, Linux). Exact PCM match (correlation 1.0, max absolute difference 0). No Whisper inference in this measurement. Not a film/audio-quality benchmark or Windows performance claim.
- Targeted suite: 23 passed (including RC240 recovery regressions; 8 new tests).
- RC4xx: 889 passed in 12.81s; RC5xx: 326 passed, 2 skipped in 13.33s. RC240 targeted suite is additional, not counted in total 1215.
- compileall: passed. Windows GUI, real Whisper/VAD transcription quality, more diverse timestamp/codec cases and runtime memory remain unverified. Fast seek may fall back for uncommon formats; no cross-session point transcript cache. Music pipeline unchanged.
