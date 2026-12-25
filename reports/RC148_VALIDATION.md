# RC148 – Dynamic Visual Recognition
Base: original RC147 source ZIP. Python package version 18.0.6rc148.

## Implemented
- `dynamic_visual.py`: bounded group scheduler, 12 FPS sampling grid. Reuses exact matches using existing cache. For grayscale uint8 frames with identical geometry, a uniform brightness shift of at most 3 intensity units may reuse a nonempty OCR anchor at confidence >= 0.95 for up to two grid ticks; independent anchor every three ticks. Low-confidence/empty anchors are independently read. No light reuse for outlined or crosscheck paths. Actual batching preserved. Approximate light reuse is not guaranteed equivalent to OCR on every image. Fixed sampling grid, variable OCR work, not variable decoding FPS.
- `video_ocr.py`: integrates scheduler, checkpoints and report counters; group commits atomic in memory; original grid indices retained. Dynamic profile used by GUI Hybrid adaptive mode; legacy modes preserved. CLI benchmark accepts `--ocr-profile dynamic` (default remains adaptive for comparable legacy benchmarking).
- `subtitle_ai.py`: strong OCR cues (>= 0.9, non-review, >= 2 samples, 250–8000 ms) provide *time regions only* to adaptive Speech-First. When recall/speech-first is active, uncovered regions get independent VAD confirmation before primary ASR; two extra scans/minute, each <= 4 seconds, no digital silence, never remove pre-existing speech spans. OCR text is not injected into Whisper. OCR-only signs may still produce false positive VAD; no guaranteed quality improvement. Other ASR modes remain unchanged. Primary checkpoint identity bumped to rc148.
- `ocr_timing.py`: native PTS window floor 125 ms prior / 62.5 ms after boundary; preserves original conservative two-sample transition rule. Refinement identity bumped to v5. Fixed failing 12 FPS real FFmpeg test.
- `main.py`: display dynamic sample reuse and VAD-confirmed regions in Hybrid review.
- No new dependencies. RC141–RC147 components retained.

## Verification
277 selected tests passed in Linux (52 matching test files; eight new tests); 509 src/tests Python files parsed successfully. Real FFmpeg generated-video PTS test passed; actual Tesseract English and Chinese synthetic-image smoke test included in RC148_TEST_RESULTS.txt. ASR/VAD inference mocked; no real speech model, Windows UI or full-suite acceptance. Smoke test not representative benchmark. No measured end-to-end acceleration, CER, or production quality gain. 12 FPS can increase decode and OCR cost over 8 FPS, especially changing backgrounds. Use balanced/precise modes or benchmark legacy adaptive profile when needed.

## Remaining
True variable decode FPS and robust text-specific visual change detection (e.g. moving backgrounds), full cross-engine budget (Whisper isolated and Hybrid recovery), AI speech/music/noise classification, source separation, independent overlap alignment, full GUI redesign, production model benchmark and Windows acceptance. RC148 implements selected visual scheduling and bounded acoustic-guidance scope, not all previous backlog.
