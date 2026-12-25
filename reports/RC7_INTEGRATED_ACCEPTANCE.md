# RC7 rc13 — Integrated Acceptance Candidate
- Base: RC7 Native Window Startup rc12.
- Linux regression: 572 passed, 1 skipped, 33.34 s (pytest summary). Four new targeted tests passed independently. Python compileall passed.
- Real FFmpeg + Tesseract English synthetic moving text: 640x360, 2 seconds, 4 samples. Detected (48,240,304,64) over 0–1 s and (208,240,320,64) over 1–2 s. This is a functional smoke test, not a film accuracy benchmark.
- Qt/PySide6 unavailable in build environment; live playback, Inspector and native Windows DPI untested.
- ASR, Chinese OCR and speaker quality on labeled real media not measured; no model inference acceptance.
- PyInstaller candidate builder updated; Windows build and clean-room offline verification not performed. No binary/model bundle supplied.
- GUI audit is not a replayable checkpoint and covers TaskWorker only. Final output validation remains per-engine.
- See docs/RC7_INTEGRATED_ACCEPTANCE_VI.md for instructions and limitations.
