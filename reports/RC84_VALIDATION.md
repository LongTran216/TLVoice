# RC84 – Smart Subtitle Region & Translation Workspace

## Implemented
- Hybrid ASR + OCR offers automatic sampled region detection or manual selection. Uses FFmpeg, Pillow and Tesseract TSV; no new dependency. Automatic proposal requires at least 3 distinct sample times and distinct Chinese text; it is advisory, not a guarantee of subtitle identity. Horizontal coverage is intentionally broad to preserve longer lines.
- Existing SubtitleRegionWidget supplies letterbox-aware dragging and eight resize handles. Coordinates are normalized against the preview image and converted to original video pixels by existing ROI conversion. Presets, frame seeking, and single-frame OCR sample test are available. Initial detection is queued and cancellable between samples; individual FFmpeg/Tesseract calls have timeouts. Explicit frame seek and sample OCR in the dialog run synchronously.
- Gemini translation hides the redundant sole engine selector while preserving its object and backend; retains language and style controls, model editing, prompt, secure key save/delete, usage and quota. Primary action and connection check use equal stretch; API tools grouped in a collapsible panel. No API policy or translation logic changed.

## Validation
- 74 selected tests passed (RC84 region, RC83 recovery, RC82 reconstruction, RC80/81 cache/runtime, video OCR extraction, OCR batch, recognition workspace next/RC31, translation52).
- Real FFmpeg/Tesseract scan, supplied 2261.366667 s video: 16 samples, 5 supporting frames; suggested ROI fractions (0, 0.7638888889, 0.95, 0.15), source pixels (0, 825, 1824, 162) for 1920x1080. Earlier 8-sample preview visually confirmed lower Chinese dialogue region. Not a complete OCR transcription or ASR benchmark.
- Windows/PySide6 UI, high DPI and real ASR inference not tested in this environment. Region is a single proposal; scene text may still be mistaken for subtitles. Confirm before scanning.

## Outstanding
- Persistent region presets/cache, multiple/time-dependent regions, synchronization with removal workspace, fully asynchronous preview and sample test, acoustic alignment of recovered cues, cross-cue recovery, speaker-aware fusion, improved gender accuracy, batch/API parity and full portable build remain outstanding. Existing removal workspace is unchanged. No claim of improved CER/DER.
