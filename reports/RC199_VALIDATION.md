# RC199 validation

- Full regression on frozen RC199 source: 2125 passed, 6 skipped, 0 failed, 112.07 seconds, exit 0.
- Targeted regression before final suite: 17 passed, 2.88 seconds.
- Initial run: 2118 passed, 6 skipped, 4 failed. Three failures resulted from changing version files while that run was in progress; the other was missing engine.ready during idle TTS reclaim. Fixed and reran the full suite without changing source during execution.
- Environment: Linux, Python 3.13.5; FFmpeg and Tesseract available. PySide6, VieNeu, faster-whisper, Sherpa-ONNX, ONNX Runtime unavailable. Six skipped tests were not counted as passed; skip reasons not captured in quiet log.
- New tests: current portable executable inventory, isolated acceptance profiles/version metadata, graceful idle reclaim for engine lacking lifecycle attribute.
- No actual Windows GUI, packaged executable, native AI inference, quality or end-to-end RAM/RTF benchmark. Source candidate only; not production certification.
