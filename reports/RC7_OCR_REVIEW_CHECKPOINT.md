# RC7 OCR Review & Checkpoint Reliability

Base: RC7 Preview, Session & Timeline Reliability (18.0.5rc2).
- Added offline sample OCR at current playback position (up to 3 frames), with text, sample-grid time and engine confidence; no edit of subtitle table.
- Added explicit rescan checkbox bypassing completed checkpoints, including empty results. Corrupt checkpoint samples are rejected and rescanned; JSON writes use unique temporary files and atomic replacement.
- Empty full-scan results now show a dialog with diagnostics and review report path; existing subtitles preserved.
- Normalizes empty text lines and non-finite/out-of-range OCR confidence before storing.
- No dependency or version changes. No claim of native frame alignment, automatic tracking, calibrated confidence, actual ONNX weights, Windows GUI or portable acceptance. All earlier backlog retained.
- Linux Python 3.13: 18 targeted tests passed, including real FFmpeg/Tesseract English sample preview, force rescan, corrupt checkpoint and invalid confidence/index. Full regression attempt not completed. Windows/PySide6 unavailable.
