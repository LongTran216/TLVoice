# 18.0.5rc15 — Intelligent OCR Acceleration (development)

Base: RC7 Quality & Runtime Acceptance rc14. CPU-only, no new dependencies.

## Delivered
- Explicit embedded text subtitle stream extraction via FFprobe/FFmpeg; selection of actual stream index; source guard and confirmation; converts to SRT (ASS positioning/style is not preserved). Bitmap PGS/DVD subtitle streams are excluded. No automatic fallback or silent language choice.
- Batches up to 24 images with 16 MiB raw group target, preserving order and cancellation; Tesseract still initializes once per group. RapidOCR+Tesseract batches only uncertain frames, and uses exact cache rather than the earlier non-batch approximate skip. It can therefore evaluate more primary frames in some cases; actual throughput depends on the video. Crosscheck checkpoint identity invalidated to avoid stale approximate reuse. No change to sampling FPS, confidence threshold, or existing 10-media-second checkpoint cadence.
- One reader and 512-entry text-result cache shared by scan/refinement when coarse scan actually runs. If coarse result comes from disk checkpoint, refinement initializes its own reader only when needed. Native PTS window logic unchanged; no accelerated seeking/resume promise. Cancellation in preview now passes through Tesseract batch path.
- Coarse/refinement/Hybrid/total wall time reported in result JSON and GUI status. `calls` is historical unique composite frame evaluation count, not number of engine processes. Timing pass reports new composite calls and cache hits.
- Sparse ROI proposal caches exact frames; reports OCR calls/hits. Still sparse localization, not continuous tracking.
- Live preview rejects non-finite gains; no longer allocates gain to expired or invalid secondary tracks. No sample-accurate or realtime mastering claim.
- Portable OCR root handling fixed for GUI and Tesseract discovery; builder copies existing tools/tesseract and runtime hook prefers bundled executable. No clean machine certification. Added `vnvoice-quality-acceptance` entry point for existing labeled CER/DER evaluator.

## Reproducible evidence and limits
- Linux actual Tesseract, 48 generated 640x96 images, DejaVuSans 30 px, text SUBTITLE NUMBER 00..47, English system model. One run with batches of 8: 1.226 s; 24: 0.845 s. 48/48 exact text equal and correct. Not an end-to-end movie benchmark, not Chinese, not Windows, no confidence equivalence claim.
- FFmpeg generated MKV with Chinese text subtitle at 500–1500 ms; stream extraction test passed, no OCR. Invalid stream rejected.
- Targeted regression: 39 passed before final gain and portable tests. Full suite collected 582 at that point; timed out after printing 528 success dots, no failure markers. Remaining 54 nodes plus final seven new/updated checks: 61 passed. No claim of clean full regression exit or Windows QA. Final edits included live mix gain handling and portable path test, verified in latter shard.
- Python compile and ZIP integrity checked at packaging.

## Remaining release gates
Professional Inspector / sample-accurate mixer with actual realtime ducking/LUFS/limiter; continuous ROI tracking; actual labeled ASR/OCR/speaker inference benchmarks, short cue recall and acoustic alignment; unified runtime for all CLI/preview jobs; resource lifecycle and dependency lock; Windows 11 native DPI and end-to-end playback; offline Portable build, inference, clean-machine testing. All existing backlog retained. This is a development source candidate, not Stable.
