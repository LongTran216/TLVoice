# RC7 Precision Timing & Recovery — 18.0.5rc5

Base: VNVoice_RC7_Ownership_Acceptance_Source.zip (18.0.5rc4).

## Implemented
- `video_ocr.frames(..., native=True)` decodes original frames in local seek windows without FPS resampling. FFmpeg showinfo PTS records are paired by ordinal to raw output frames and converted to media-relative milliseconds. Non-monotonic, out-of-window or missing PTS fails explicitly. Maximum two seconds, 240 frames and 64 MiB pixel buffer per window; additional decoder/cache overhead not included.
- Optional OCR boundary refinement calls native mode; the main coarse scan still samples at profile FPS. The existing monotonic transition and overlap guards remain. Hybrid speech timecodes are unchanged.
- Atomic per-boundary refinement checkpoint keyed by coarse rows, settings and the existing source/engine checkpoint path. Completed decisions, including unresolved decisions, are replayed through overlap guards. Explicit rescan clears old refinement state. GUI displays resumed count and explains PTS refinement.
- No dependency changes. Original OCR engines, checkpoint and cancellation interfaces retained.

## Scope limits
Native PTS here covers the optional local boundary pass, not the initial scan or missed-caption recovery. Windows FFmpeg compatibility, genuine OCR inference, timing accuracy on labeled movies, complex input timestamp origins and dynamic ROI remain unverified. No full RC7 acceptance. Other roadmap items (ASR, speaker calibration, TTS, workspace, visual restoration, realtime mixer, lockfile, portable packaging) remain open. The source ZIP is not a portable binary or a model bundle.

## Verification
- Final Linux Python 3.13.5 regression: 546 passed, 1 skipped (31.33 s). Includes actual FFmpeg synthetic CFR/VFR media and interrupted boundary resume, with injected OCR reader.
- Python compileall passed.
- Windows Python 3.11, Qt GUI, real model inference and Portable remain unverified.
