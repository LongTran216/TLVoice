# RC229 – Unified Smart Workflow

- Single-query read-only history and resume lists; indexed SQLite history; atomic claim/start and cancel; owner-token checks in task runners and GUI audit; batch interruption pauses the queue and preserves completed results. 178 selected tests passed; synthetic history benchmark recorded separately. Native AI, Windows/DPI, full regression and Portable Offline acceptance pending.

# RC228 – Intelligent TTS & Audio Director

- Validate only the private fitted-cache snapshot (checksum, format, samples and measured overflow still required); cancellation in fitting/recovery and strict sample-read checks; reject non-finite cue boundaries before synthesis; protect registered voice reference metadata during checkpointed rendering. Report actual base synthesis, cache reuse, edge trimming and internal pause recovery in timing review. 109 selected tests passed; full native/AI benchmarks and Windows/Portable acceptance pending.

# RC227 – Precision Intelligence

- Complete word evidence before deferral; preserve disputed transcript content on single retry; indexed protected time intervals, bounded PCM zero checks, truncated PCM checks and versioned retry checkpoint. 94 selected tests passed; native benchmarks, full suite, Windows/Portable acceptance pending.

# RC226 – Adaptive Performance Engine

- Read-only single-flight periodic voice scan; stale snapshot rejection; execution wait/work timing; bounded ASR FFmpeg filter threads. 91 selected tests passed. Native Windows, full regression, model performance and Portable acceptance pending.

## RC142 – Adaptive Acoustic Intelligence
- VAD bổ sung có ngân sách, Beam/gain thích ứng theo cụm, ưu tiên kiểm chứng vùng VAD.
- Model lease sửa câu, kiểm tra nguồn và xem trước kế hoạch.
- 238 test chọn lọc đạt; xem reports/RC142_VALIDATION.md về phạm vi và giới hạn.

## RC140 – Exact Region Recognition Reuse
- Reuse recognition results within the same adaptive audit for identical PCM reader, sample interval, gain and channel. Retain separate raw/filtered/stereo evidence.
- Skip stereo ranking for mono-only inputs; retain bandpass fallback.
- 168 focused regression tests passed. See reports/RC140_VALIDATION.md.

## 18.0.6rc131 — Adaptive Dubbing: measured fit reuse

- Reuse validated measured FFmpeg cue fitting across review and render with content-addressed cache, checksums and bounded cleanup.
- Shared measured overflow validation and review cache statistics.
- See reports/RC131_VALIDATION.md for remaining backlog and limitations.

# 18.0.6rc130 — Intelligent Production Core
- Dependency-aware production checkpoint invalidation, per-stage telemetry, and voice reference change detection. See reports/RC130_VALIDATION.md.

# 18.0.5rc11 — OCR confidence fix
- Explicit TSV output without config files, Chinese-only choices, clearer preview confidence and cache invalidation. See reports/RC7_OCR_CONFIDENCE_FIX.md.

# 18.0.5rc7 — Dubbing, Speaker & Workspace Safety
- Cancellable audio filters, block mixing, indexed speaker sample selection, stale ROI result protection, timeline refresh. Development snapshot; see reports/RC7_DUB_SPEAKER_WORKSPACE.md.

# 18.0.5rc6 — RC7 ASR Runtime & Timing Safety
- Cancellable FFmpeg extraction, monotonic ASR progress, guarded onset correction and retry timestamps. 549 tests passed, 1 skipped on Linux. Development snapshot.

# 18.0.5rc5 — RC7 PTS & OCR Resume
- Native-frame PTS boundary refinement, per-boundary checkpoint and visible resume count. No new dependency. Development snapshot; see reports/RC7_PTS_RESUME.md.

# 18.0.5rc3 — RC7 Runtime & OCR Reliability
- Adaptive thread budget, transactional job state, checkpoint preservation, OCR refinement and incomplete stream safeguards.
- 25 targeted tests passed; development snapshot. See reports/RC7_RUNTIME_OCR_UPGRADE.md.

# RC7 – OCR Setup & Model Management (18.0.5rc2)
- Explicit engine provisioning, isolated Fast/Best model storage, offline checks and GUI setup. See reports/RC7_OCR_SETUP.md.

# 18.0.5rc2 — RC7 Reliability & Translation Workspace
- Task retry/checkpoint, WAV validation, atomic TTS, queued render isolation, bounded OCR and compact translation controls.
- See reports/RC7_RELIABILITY_UPGRADE.md. Development snapshot; no RC7 acceptance.

# 14.1 Engineering Preview
- Model-preserving adaptive ASR, bounded same-model retries, CPU presets.
- Hugging Face cached login support.
- No dependency changes.

# 14.0 Unified AI Runtime — engineering preview
- Shared interpreter for both speaker engines; independent subprocesses retained.
- Candidate CPU dependency matrix, one UV resolution transaction. No verified lock shipped.
- Consolidated historical documentation. Legacy scripts archived for reference only.
- Winget no longer required by INSTALL.bat; media tools must be installed separately.
- Windows clean install and real inference not verified. WhisperX not integrated.


# Consolidated development history


---

## BALANCED_12_3_32_RELEASE_NOTES.md

# VNVoice Studio 12.3.32 — Balanced CPU pipeline

Changes in `src/vnvoice/balanced_subtitle_removal.py`:
- Encode directly to H.264 with FFmpeg rawvideo pipe, preserving original audio where possible; removes intermediate lossy `mp4v` encode.
- OCR on a bounded interval, plus earlier OCR when the subtitle region changes; inpaint only the detected bounding rectangle.
- Keep original source intact; validate output with ffprobe before atomic replacement; handle cancellation and FFmpeg process cleanup.
- Reject clearly variable-frame-rate input rather than silently lose frame timestamps.
- Preserve existing `remove_balanced` and `preview_balanced_frame` interfaces and GUI wiring.

## Limits
- This is still OCR + spatial inpainting, **not** temporal video inpainting or neural restoration. It cannot reliably restore hidden moving detail.
- Video with variable frame rate needs conversion to CFR beforehand.
- Tesseract and language data must be installed. Requires FFmpeg, ffprobe, OpenCV, pytesseract.
- No native Windows GUI validation was possible in the Linux test environment.

## Tests performed
- `PYTHONPATH=src python -m pytest -q tests/test_balanced_1232.py` — 2 passed.
- `PYTHONPATH=src python -m pytest -q tests/test_balanced_1232.py tests/test_subtitle_removal_1232.py tests/test_smart_subtitle_1235.py tests/test_v12318_workspace_layout.py` — 9 passed, 2 failed in pre-existing layout assertions targeting old GUI source snippets. These tests were not changed.
- End-to-end smoke test generates a synthetic 2-second MP4 with audio using FFmpeg, uses mocked OCR, encodes the output and validates audio/video streams. Not a visual quality benchmark.


---

## CHANGELOG.md

# VNVoice Studio 2.0 — Changelog

## Nâng cấp
- Làm mới giao diện theo phong cách studio tối, tăng kích thước cửa sổ, tab có nhãn trực quan và trạng thái sẵn sàng/đang chạy/lỗi.
- Sửa vòng đời QThread: giữ tham chiếu worker/thread, xử lý lỗi qua slot của GUI và dọn tham chiếu khi thread kết thúc.
- Tự thêm phần mở rộng đầu ra khi người dùng bỏ trống; chuẩn hóa phần mở rộng theo tác vụ; tự tạo thư mục cha.
- Clone giọng kiểm tra file tham chiếu, lưu file vào thư viện; đăng ký lại tên hồ sơ cũ sẽ cập nhật thay vì lỗi UNIQUE.
- Bổ sung chuyển văn bản đã mở trong tab Tài liệu sang TTS.
- Bổ sung xuất manifest CSV cho dataset, kiểm tra transcript `.txt` trùng tên với file âm thanh.
- Giữ rõ giới hạn: SRT vẫn là timestamp ước lượng; manifest không phải huấn luyện; clone là zero-shot bằng audio tham chiếu, không fine-tune model.

## Kiểm tra
- `python -m compileall -q src tests`
- `PYTHONPATH=src python -m pytest -q` — 7 tests passed trong môi trường build.
- Chưa xác nhận runtime GUI, VieNeu inference hay PyInstaller trên máy Windows của người dùng.


---

## CHANGELOG_V3.md

# VNVoice Studio 3.0

- Pipeline TTS theo đoạn, lưu từng đoạn và khôi phục theo nội dung/cấu hình.
- Ghép WAV và xuất MP3 qua FFmpeg, tốc độ hậu kỳ 0.5–2.0.
- Giao diện chọn kích thước đoạn, tốc độ, tên dự án và tiến trình TTS.
- Phát thử giọng tham chiếu, nhãn giọng, lịch sử và dự án.
- Đọc tài liệu theo chương, OCR PDF tùy chọn, SRT theo thời lượng WAV.
- API key cho API, API TTS dài tối đa 500.000 ký tự trên request (không phải bảo đảm khả năng xử lý).
- 12 bài kiểm tra tự động đạt trong môi trường tạo mã nguồn.

**Chưa hoàn thành:** fine-tuning, forced alignment từng từ, queue/hủy tác vụ GUI, kiểm thử VieNeu ONNX trên Windows.


---

## EXPORT_FIX_12_2_3.md

# VNVoice Studio 12.2.3 – Export subtitle safety fix

## Confirmed cause
Previously, unchecking **Ghi phụ đề trực tiếp lên video** disabled hard burn-in but **enabled soft subtitle muxing** (`mov_text`). The video player could then show subtitles automatically.

## Changed
- Unchecked = no hard subtitles, no soft subtitles; existing source subtitle tracks are excluded (`-sn`).
- Checked = burn ASS onto video, without duplicating embedded subtitle tracks.
- Internal API now requires `include_soft_subtitles=True` for optional soft subtitle muxing; UI does not enable it.
- Unchecked and no narration = clear error instead of silently producing unwanted subtitle video.
- No ASS sidecar is generated by video export when subtitles are unchecked.

## Notes
If the **source video already has hardcoded text in its image pixels**, FFmpeg stream mapping cannot remove it. A separate restoration/editing step is necessary.

## Validation
Run `python -m pytest tests/test_export_no_unwanted_subtitles.py -q` after installing project dependencies. Windows GUI, real FFmpeg rendering, AI inference and portable deployment must still be validated on target PC.


---

## FIX_12_3_24.md

OCR preflight prevents raw cv2 import failures. Install: uv sync --extra ocr. Tesseract executable and language data are additional requirements. Layout remains under investigation.


---

## FIX_6.6_UNIFORM_BACKGROUNDS.md

# VNVoice Studio 6.6 — Đồng nhất nền và viền

- Giữ phiên bản 6.6, không thay đổi chức năng TTS, Whisper, Gemini, video hay lồng tiếng.
- Bỏ màu nền áp dụng đại trà lên tất cả QWidget; các widget chứa bố cục không còn bị tô thành mảng chữ nhật riêng.
- Nhãn, checkbox, radio button và tiêu đề groupbox có nền trong suốt.
- Groupbox giữ đường viền nhóm nhưng không có nền màu riêng.
- Giữ nguyên nền của ô nhập liệu, bảng, nút, video và nhãn trạng thái để bảo đảm dễ nhận biết.
- Theme Creative không bị bảng màu Neon xanh ghi đè khi chuyển giao diện.

## Chạy trên Windows PowerShell

```powershell
cd "D:\tool\VNVoice_Studio_6.6_Uniform_Background\VNVoice"
uv sync --python 3.11 --link-mode copy
uv run vnvoice
```

Có thể chạy `uv run --no-sync vnvoice` nếu môi trường đã cài đầy đủ.

Đã kiểm tra bằng compileall và pytest trên môi trường tạo gói. Chưa kiểm thử giao diện trực tiếp trên Windows.


---

## FIX_COLORS_3.1.1.md

# VNVoice Studio 3.1.1 – Sửa màu chữ giao diện

- Sửa màu chữ QTextEdit, QPlainTextEdit, QLineEdit, QComboBox và hộp thoại QMessageBox.
- Sửa thanh tiến trình chữ trắng trên nền tối, phần tiến trình màu xanh.
- Bổ sung bảng màu QPalette cho Qt Fusion và các hộp thoại hệ thống.
- Giữ nguyên các chức năng của bản 3.1.

## Cài đặt
Giải nén ZIP, vào thư mục VNVoice chứa pyproject.toml, chạy `uv sync` rồi `uv run vnvoice`.

Lưu ý: kiểm tra màu sắc thực tế trên Windows với ảnh chụp màn hình sau khi chạy.


---

## GEMINI_10.8.2_FIX.md

# VNVoice 10.8.2 — Gemini HTTP 429 recovery

- Lưu checkpoint từng lô tại `%LOCALAPPDATA%\\VNVoice\\gemini_checkpoints` (hoặc `~/.cache/VNVoice/gemini_checkpoints`). Không lưu API key.
- Tự tiếp tục các lô đã dịch khi chạy lại với cùng nội dung, ngôn ngữ, model, prompt và batch size.
- Chờ 8 giây giữa các lô mới; thử lại lỗi 429/5xx có giới hạn và ưu tiên `Retry-After`.
- Khi quota cạn, dừng và giữ checkpoint; không tự đổi API key hoặc model.
- Chỉ cập nhật phụ đề trên GUI khi dịch xong toàn bộ, tránh ghi đè dữ liệu chưa hoàn chỉnh.
- Để tiếp tục, giữ nguyên phụ đề gốc, model, prompt rồi bấm Dịch lại sau khi quota phục hồi.
- Việc tăng thời gian chờ không giải quyết quota đã hết; kiểm tra Google AI Studio.


---

## INSTALLATION_13_1_1.md

# VNVoice Studio 13.1.1 - installation fix

## Fixed
- INSTALL_13_1.bat previously omitted the `tts_vieneu` optional dependency.
- The updated installer includes VieNeu, Faster-Whisper, SpeechBrain, stable-ts and the application.
- Removed forced Torch/Torchaudio 2.3.1 downgrades from the installer. `uv` resolves compatible versions; **this does not guarantee all engines will work together**.
- Adds a metadata/module presence check. This does not load AI models or prove CPU inference.

## Commands (PowerShell, in VNVoice folder)
```powershell
.\INSTALL_13_1_1.bat
.\INSTALL_MODELS_13_1.bat --model speechbrain
.\INSTALL_MODELS_13_1.bat --model whisper-medium
.\VERIFY_13_1.bat --inference
uv run --no-sync vnvoice-engine-check
.\RUN_13_1.bat
```

## VieNeu weights
`vieneu>=3.3.0` is installed by the installer. The model downloader does **not** claim to download VieNeu weights: the specific repo, ONNX files and model initialization depend on the installed version and configuration. Test synthesis with network access first, then verify the cache before disconnecting. `INSTALL_MODELS_13_1.bat --model vieneu` prints this limitation rather than reporting false success.

## Important
- Use a NEW folder/venv; back up existing installations. Installer changes dependency versions based on resolution and does not freeze a fully tested CPU stack.
- `uv pip check` checks declared package requirements only; test GUI, TTS and ASR on Windows separately.
- Optional advanced pyannote and WhisperX are not installed by this base installer.


---

## INSTALL_SPEAKERS.md

# VNVoice 13.2 Speaker engines

- SpeechBrain ECAPA-TDNN is the default. It clusters embeddings of existing subtitle time ranges; it is not a complete diarization model.
- Optional pyannote Community-1 detects speech turns independently of subtitle cues, in `.venv-pyannote` to isolate dependencies. CPU inference may be slow.
- WeSpeaker is not supported and is not installed by these scripts.

Windows PowerShell, from the VNVoice folder:

```powershell
.\INSTALL_13_2.bat
.\INSTALL_MODELS_13_2.bat --model speechbrain
.\VERIFY_13_2.bat
```

Optional advanced model:

1. Accept the terms of `pyannote/speaker-diarization-community-1` on Hugging Face and create an access token.
2. Run `.\INSTALL_PYANNOTE_13_2.bat`.
3. Set `$env:HF_TOKEN = 'your-token'` in the current PowerShell session.
4. Run `.\INSTALL_MODELS_13_2.bat --model pyannote`.
5. Run `.\VERIFY_13_2.bat`.

The token is never embedded in the source. `snapshot_download` caches model files locally. If the model references other gated repositories or runtime files, additional acceptance/download may be required. Test inference while online before using offline.

`INSTALL_MODELS_13_2.bat --model whisper-medium` downloads an optional Whisper model. VieNeu weights are not auto-downloaded by this script because the exact repository/layout for the installed engine has not been verified; run the engine's model setup and confirm synthesis before disconnecting.

The installer does not downgrade Torch to a fixed old version. Dependency resolution still may update packages; use a new folder and a backup for stable deployments.


---

## INSTALL_SUBTITLE_OFFLINE.md

# Nhận dạng phụ đề offline

Trong PowerShell tại thư mục VNVoice:

```powershell
uv sync --extra ocr --extra subtitle_offline
uv run python -c "from faster_whisper import WhisperModel; print('Faster-Whisper OK')"
uv run vnvoice
```

Tùy chọn `subtitle_offline` cài Faster-Whisper; OCR không tự cài ASR.


---

## MODEL_SETUP_12_6_2.md

# Archived documentation

This historical document is superseded by `RELEASE_NOTES_13_1.md`. See the current installation and model instructions there.


---

## README_12_3_1.md

# VNVoice Studio 12.3.1 — Atomic Completion Fix

This is a **source maintenance release, not a fully validated Stable/Portable Offline release**.

## Fixed
- SQLite completion state and 100% progress are now written in the **same transaction**.
- Removed the redundant, racy 100% update in both task runners.
- Project metadata now reflects 12.3.1.
- Added regression tests for atomic completion.

## Still outstanding
- Full GUI/engine integration of the task runner and restart-safe resume.
- Acoustic overlap inference model integration and validation.
- Vietnamese forced alignment with acoustic model and real-media benchmark.
- Full UI refactor, Windows DPI tests, portable runtime/model bundle.
- Real Windows 11 clean-machine, CPU inference and end-to-end tests.

Do not replace a production installation without testing on your machine.


---

## README_12_3_11.md

# VNVoice Studio 12.3.11 — Visual Inspector stability patch

This is an incremental source patch, NOT a complete VNVoice 13 release.

## Changes
- Fix incorrect QMessageBox invocation when a selected video is missing.
- Show frame-based progress (processed frames / total) instead of an indefinite spinner.
- Preserve OCR auto-discovery and fallback from 12.3.10.
- Keep analysis in a Qt worker thread.
- Set a reasonable minimum inspector window size.

## Run (Windows PowerShell)
```powershell
cd <extracted-folder>\VNVoice
uv sync --extra ocr
uv run vnvoice-visual-gui
```

## Verification
Unit tests run in a Linux environment; Windows GUI and complete app workflows have not been validated.
This patch does not implement the promised comprehensive UI redesign, AI subtitle detection, or video restoration.


---

## README_12_3_13_INTERACTIVE_MASK.md

# VNVoice 12.3.13 — Interactive Mask & Subtitle Seek

- Kéo trong khung vàng để di chuyển; kéo 8 nút điều khiển để thay đổi kích thước.
- Nhấn vào preview rồi dùng phím mũi tên để dịch 1 pixel, Shift + mũi tên để dịch 10 pixel.
- Thanh kéo thời gian dùng để chuyển nhanh đến khung hình; nhấn **Xem khung hình** để cập nhật ảnh.
- **Tìm mốc chữ**: OCR lấy mẫu 12 thời điểm trên video (có thể bỏ sót phụ đề ngắn); nút **Chữ trước/sau** nhảy tới mốc phát hiện.
- Vùng chọn được tính theo pixel video gốc, tự bù viền đen của preview.
- Đánh giá hiệu năng thực tế (cần FFmpeg, OpenCV):
  `uv run python -m vnvoice.removal_benchmark "video.mp4" --region 637 867 650 90 --seconds 5`
- Delogo đo cả giải mã và mã hóa; OpenCV đo inpainting không tính mã hóa. OCR phụ thuộc ngôn ngữ và số lần nhận dạng, chưa đo trong benchmark này.
- Không tự khẳng định chất lượng phục hồi: delogo và inpainting có thể tạo vệt hoặc làm mờ chi tiết.
- Không ghi đè video nguồn trong phép đo benchmark.


---

## README_12_3_2.md

# VNVoice 12.3.2 — Subtitle Removal Core (experimental)

Added `vnvoice.subtitle_removal` as an **offline command-line tool**; not yet integrated into the PySide6 interface.

Soft subtitles (lossless removal of subtitle tracks):

```powershell
.\REMOVE_SOURCE_SUBTITLES_12_3_2.bat "input.mkv" "output.mkv" --mode soft
```

Burned-in subtitles (manual rectangular region, lossy FFmpeg delogo interpolation):

```powershell
.\REMOVE_SOURCE_SUBTITLES_12_3_2.bat "input.mp4" "output.mp4" --mode region --region 250 900 1400 120
```

Coordinates are pixels in the source video; adjust to its actual resolution. This mode processes the specified rectangle for the whole video. It is **not AI detection, not neural inpainting**, and can visibly distort the background or damage other objects. Review the result before using it. Never use the same input and output path.

The existing video-export logic remains unchanged; subtitle removal is a separate preprocessing step. No models or Python runtime are bundled in this source ZIP. This is **not a Stable/Portable Offline release**. No Windows 11 clean-machine test has been completed.


---

## README_12_3_3_SUBTITLE_REMOVAL.md

# VNVoice Studio 12.3.3 – Subtitle Removal GUI

## Implemented
- Video & Lồng tiếng > Xóa phụ đề gốc: choose input/output, soft or manual hard-subtitle region, preview a video frame, configure X/Y/W/H, enqueue processing, report FFmpeg progress, and use existing cancel button.
- Soft subtitles: FFmpeg stream-copy video/audio while excluding subtitle/data streams.
- Hard subtitles: FFmpeg delogo applied to an explicitly selected rectangle. This is **not AI/OCR/inpainting** and cannot guarantee accurate background reconstruction.
- Source and destination cannot be the same; temporary output is validated and atomically moved into place on success. Failed/cancelled jobs clean up partial output.
- FFprobe checks region bounds and output video/subtitle streams.

## Known limits
- GUI region is selected by numeric coordinates, not drag-and-drop; preview is a still image.
- Hard subtitle region is static throughout the video; moving subtitles require multiple passes or a different model.
- FFmpeg stderr is suppressed in progress mode, so detailed encoder diagnostics are not yet available.
- Cancellation is cooperative and depends on FFmpeg emitting progress; it is not guaranteed to be immediate if FFmpeg hangs.
- 5 existing regression tests remain failing (dubbing time-fit policy and stale navigation test); see TEST_RESULTS_12_3_3.txt.
- No full Windows 11 clean machine test, no bundled Python runtime or AI models. Not Stable/Portable.

## Run
From VNVoice directory, after installing dependencies, use START_STUDIO_12.bat. Open Video & Lồng tiếng > Xóa phụ đề gốc.


---

## README_12_3_4.md

# VNVoice Studio 12.3.4 — Visual Region Selection

## New
- Video preview accepts drag-to-select; coordinates are mapped from letterboxed preview to original video pixels.
- Selection overlay and X/Y/Width/Height controls stay synchronized.
- FFmpeg stderr is captured into a temporary file; export errors now show the actual FFmpeg diagnostic and exit code.
- Soft subtitle removal and existing region-based `delogo` remain available.

## Scope and limitations
- This is **not** OCR/AI subtitle detection, temporal inpainting, or neural restoration. Those require separate model integration and validation.
- The new Qt preview cannot be validated on clean Windows 11 in this Linux environment.
- This source ZIP is **not** a bundled offline portable executable. It contains no model weights/runtime.
- Drag selection works on the frame extracted at the selected second; video dimensions must match that frame.
- If FFmpeg reports an error, send its detailed message. Do not overwrite original footage.

## Usage
1. Install and start as for 12.3.3.
2. Open Video & Dubbing > Remove source subtitles.
3. Select input and output. Choose hard subtitle region mode.
4. Select a timestamp, click Preview Frame, then drag a rectangle over the subtitle.
5. Confirm the highlighted rectangle, then export. For changing subtitle positions, process separate intervals externally; this release does not track subtitles over time.


---

## README_12_3_5.md

# VNVoice 12.3.5 — OCR + OpenCV experimental integration

This is NOT a stable, complete AI video inpainting or offline portable release.

## New features
- New UI mode "OCR tự động + phục hồi OpenCV (CPU)" in subtitle removal tab.
- OCR button proposes a bounding region on a selected preview frame.
- CPU per-frame OCR and OpenCV Telea inpainting, original audio remuxed with FFmpeg.
- Output saved atomically; source file never overwritten.
- Existing soft-subtitle and manual delogo modes preserved.
- Corrected a Python f-string quoting syntax error in subtitle_removal.py.

## Required external components
- `pip install opencv-python pytesseract` in VNVoice environment.
- Install **Tesseract OCR** separately and Chinese simplified (`chi_sim`) and English (`eng`) traineddata.
- FFmpeg and FFprobe in PATH or configured in VNVoice.
- Models, OCR binaries, and runtimes are NOT included in this source archive.

## Limitations
- OCR each frame is slow on CPU and may miss or falsely detect text.
- OpenCV Telea is spatial interpolation, NOT temporal or neural video inpainting.
- OCR may erase scene text near the bottom; always preview and retain originals.
- Not yet tested end-to-end on Windows 11 or the user's actual video.
- The original suite still has known regression failures.


---

## README_12_3_6.md

# VNVoice Studio 12.3.6 — OCR runtime discovery (source patch)

Fixes the reported `tesseract is not installed or it's not in your PATH` error when a valid local Tesseract installation is available. Searches a bundled `engines/tesseract/tesseract.exe`, Windows Program Files, configured `VNVOICE_TESSERACT_EXE`, and PATH; validates `chi_sim` and `eng` language data before starting OCR. If absent, displays a Vietnamese actionable diagnostic rather than a raw pytesseract exception.

To bundle offline, place a licensed Windows Tesseract distribution and its tessdata files (including chi_sim.traineddata and eng.traineddata) in `VNVoice/engines/tesseract/`. This source ZIP does NOT contain the Tesseract executable or OCR model weights. No auto-download is attempted.

This does NOT implement temporal/neural video inpainting, automatic subtitle-vs-scene-text classification, or a fully verified Windows portable build. OCR+OpenCV is still spatial inpainting. The rest of the 12.3.x application remains subject to existing regression failures and Windows E2E testing.


---

## README_12_3_9.md

# VNVoice Studio 12.3.9 — Smart Visual Inspector

This is an incremental source update based on 12.3.8, not a verified full Windows release.

## Run on Windows PowerShell

```powershell
uv sync
uv run vnvoice-visual-gui
```

Choose a video, set frame count, click Phân tích. Frame thumbnails and JSON report are saved next to the source under `<stem>_visual_audit`. The source video is not modified. Optional OCR requires both Tesseract executable in PATH and `pytesseract` + `Pillow` installed. OCR only scans the bottom 45% of sampled frames; OCR findings are not definitive proof of hard subtitles.

CLI alternative:

```powershell
uv run vnvoice-visual-inspector "D:\tool\VNVoice\video.mp4" --samples 8
```

Optional OCR: append `--ocr`. A successful scan requires FFmpeg and FFprobe on PATH.

## Limitations

- No automatic subtitle region tracking or video inpainting in this release.
- OCR is optional and not automatically installed by this update.
- The GUI uses background worker thread and does not yet offer cooperative cancellation during FFmpeg extraction.
- Full Windows end-to-end test and legacy regression suite have not been completed.


---

## README_12_3_ENGINEERING.md

VNVoice Studio 12.3 Engineering Preview

Based on 12.2.3 export fix. New modules are engineering building blocks, not yet wired to every GUI action:
- task_runtime.py: explicit registered task handlers, persisted checkpoints, cooperative cancellation, crash recovery.
- acoustic_overlap.py: validated predictions from an injected real acoustic model; no detector model is bundled.
- vietnamese_alignment.py: aligns text only when matching genuine Whisper word timestamps exist.
- BUILD_PORTABLE_OFFLINE_12_3.ps1: preliminary builder requiring local venv, FFmpeg and Whisper weights.

NOT FINISHED: all-engine progress/resume GUI integration; real acoustic overlap inference; forced alignment for arbitrary translated Vietnamese subtitles; full UI refactor; bundling all TTS/diarization models; Windows clean-machine test.
Do not label this package Stable or complete Portable Offline.


---

## README_13_3.md

# VNVoice Studio 13.3 – Stability & Cleanup

Based on the complete 13.2 source tree. This is an incremental maintenance release, not a full implementation of every proposed 13.3 AI/UI feature.

## Windows 11

1. `INSTALL.bat` – installs existing core dependencies (requires uv).
2. `INSTALL_MODELS.bat --model speechbrain` – downloads SpeechBrain weights.
3. `VERIFY.bat` – checks environment and model-file status.
4. `RUN.bat` – launches existing application.

Optional: `INSTALL_PYANNOTE_13_2.bat` installs isolated pyannote; access to Community-1 requires accepted Hugging Face terms and `HF_TOKEN`.

## Scope and limitations

- Documentation history preserved in docs/archive and indexed in docs/DEVELOPMENT_HISTORY.md.
- Historical test reports moved to reports/test_results.
- Legacy installer scripts retained because existing tooling may reference them.
- `scripts/model_manager_13_3.py` is a read-only CLI diagnostic; **not** a new GUI tab.
- Inference on Windows CPU and real video workflows has **not** been validated in this build environment.
- Advanced subtitle alignment, removal and UI redesign remain planned, not claimed complete.


---

## README_FIX_12_3_27.md

# VNVoice Studio 12.3.27 — Remove Screen OCR

The Screen OCR dialog and its launch button are absent from the packaged Python sources. Video-file OCR is retained.

**Important:** If the old dialog still appears, Windows is running an older source folder, shortcut, executable or process. This ZIP cannot remove old installations automatically.

1. Close every running VNVoice instance.
2. Extract this ZIP to a **new** folder (do not merge into the old folder).
3. Open PowerShell in the new `VNVoice` directory.
4. Run `uv sync` then `uv run python VERIFY_ACTIVE_INSTALL.py`.
5. Confirm the printed path points to the new folder; run `uv run vnvoice`.

`Tesseract` is still required for video OCR features; Screen OCR removal does not remove that dependency.

This release has passed static checks, not a live Windows GUI regression test.


---

## README_RELEASE_12_2_2.md

# Archived documentation

This historical document is superseded by `RELEASE_NOTES_13_1.md`. See the current installation and model instructions there.


---

## README_STUDIO_12.md

# Archived documentation

This historical document is superseded by `RELEASE_NOTES_13_1.md`. See the current installation and model instructions there.


---

## README_STUDIO_12_1.md

# VNVoice Studio 12.1 — Task Progress Foundation

This is an incremental source release based on 12.0.1, **not** a finished implementation of all roadmap features.

## Delivered
- Whisper transcription emits progress based on actual end timestamps of decoded audio segments divided by the extracted WAV duration. Progress updates are monotonic only if the model emits ordered segments; the UI caps active progress at 99%.
- Task progress bar uses indeterminate mode while an engine initializes or does not expose measurable progress, instead of displaying a misleading 0%.
- Explicit Whisper model downloads show the number of MiB currently saved on disk, with unknown total rather than a fabricated percentage. Downloads are never automatic.
- Model readiness preflight and offline-only transcription remain intact.
- Added three focused regression tests.

## Not yet delivered
- Accurate network download percentage, speed, ETA, and resumable download UI. Hugging Face's downloader currently exposes no integrated byte-level callback in this build.
- Unified stage-aware progress for every engine (some engines still lack callback support).
- Persistent GUI queue recovery / resume for every engine. Existing JobStore/TaskSupervisor are retained, not yet migrated across all GUI tasks.
- Speaker confidence/overlap detection, full UI refactor, complete portable runtime/model bundle, Windows clean-machine validation.

## Installation
1. Extract in a **new folder**; do not overwrite your working 12.0.1 installation.
2. In PowerShell from the VNVoice directory run `./INSTALL_STUDIO_12.bat` then `./START_STUDIO_12.bat`.
3. Use Settings > Whisper model manager to install models explicitly before ASR.
4. To run focused tests: `.venv\\Scripts\\python.exe -m pytest tests/test_121_progress.py -q`.

## Verification limitations
Static compilation and Linux-only lightweight tests cannot establish Windows GUI, audio device, FFmpeg, model inference, or portable compatibility. Verify on Windows 11 with a short test video before migrating production projects.


---

## README_STUDIO_12_1_1.md

# VNVoice Studio 12.1.1 – Stability update

## Scope
This is a focused maintenance release based on 12.1. It does **not** claim completion of all 12.1 objectives or 12.2 speaker enhancements.

- Model download requires explicit user confirmation and `allow_network=True`.
- Duplicate concurrent downloads for the same model directory are rejected.
- A model already present is reused without another download.
- Model status is local-only. UI displays actual bytes saved and observed filesystem growth rate; **not** a fabricated percent/ETA.
- Model readiness is checked before offline ASR begins.
- Existing ASR/TTS/speaker modules are retained.

## Run (PowerShell)
```
.\INSTALL_STUDIO_12.bat
.\START_STUDIO_12.bat
```

## Limitations
- Download total and ETA remain unavailable; Hugging Face may write temporary files or download files in parallel, so observed filesystem throughput is not network throughput.
- Checkpoint/resume for every GUI operation is not yet integrated.
- No real Windows GUI, CPU inference or clean-Windows validation was possible in this build environment.
- This source archive does not include Python runtime, FFmpeg binaries, or model weights; it is not an offline portable distribution.


---

## README_STUDIO_12_2.md

# VNVoice Studio 12.2 — Speaker diagnostics and progress foundation

Based on 12.1.1. This is an **integration candidate**, not a certified stable release.

## Changes
- `speaker_quality.assess_cues` flags low temporal support, near ties, and conflicts between speaker intervals; these are diagnostics, NOT actual acoustic overlapping-speech detection and NOT calibrated probabilities.
- `SpeakerTurn.support_score` carries an optional cluster-centroid cosine similarity from the isolated speaker worker. Old 3-column results still work. Similarity is NOT identity confidence.
- Speaker result status now displays counts of uncertain assignments and conflicting intervals; manual speaker labels remain editable.
- Speaker embedding cache version bumped to avoid reusing stale cache from previous pipeline.
- `progress_events.ProgressTracker` offers a stage-aware callback protocol: unknown percentage is `None`, monotonic within each stage, and never claims 100% before successful finalization.

## Remaining work before stable 12.2
- Acoustic overlap detector that independently finds simultaneous speakers; current interval conflicts do not establish simultaneous speech.
- Calibration of speaker confidence against labeled Vietnamese evaluation data.
- Forced alignment and word-level timecode validation on real videos.
- Integrate the unified progress event protocol into all engine workers and persistent GUI queue.
- Windows 11 clean-install, CPU inference, and portable offline validation.

## Tests
Run `python -m pytest tests/test_122_speaker_progress.py -q` from the VNVoice directory after installation.
Existing install and launch scripts remain `INSTALL_STUDIO_12.bat` and `START_STUDIO_12.bat`.


---

## README_STUDIO_12_2_1.md

# VNVoice Studio 12.2.1 — Stability & Diagnostics

This is a **source integration / regression candidate**, not a verified Windows 11 release.

## Implemented
- Stage-local ETA and monotonic progress; unknown progress stays indeterminate; non-finite values rejected.
- Speaker temporal support now unions same-speaker overlapping annotations to prevent inflated scores.
- Explicitly flags unknown speaker labels as ambiguous and rejects invalid ambiguity margins.
- Model inventory excludes symlinked files from aggregate byte telemetry.
- New targeted regression tests in `tests/test_1221_stability.py`.

## Not implemented / not certified
- Acoustic overlap detection and calibrated speaker confidence.
- Forced alignment improvements on labeled Vietnamese recordings.
- Complete GUI task checkpoint/resume and per-engine measured progress.
- Offline runtime/model bundle and clean Windows 11 validation.

## Run
From `VNVoice` in PowerShell:

```powershell
.\INSTALL_STUDIO_12.bat
.\START_STUDIO_12.bat
```

For tests after installing dependencies: `uv run --extra test pytest tests/test_1221_stability.py -q`.
Keep 12.2 as rollback. Do not overwrite a working installation.


---

## README_UNIFIED_11_6.md

# Archived documentation

This historical document is superseded by `RELEASE_NOTES_13_1.md`. See the current installation and model instructions there.


---

## README_V3.md

# VNVoice Studio 3.0 – Mã nguồn nâng cấp

## Chạy trên Windows 11

Giải nén ZIP, mở PowerShell **trong thư mục `VNVoice` có `pyproject.toml`**:

```powershell
uv sync
uv run python -m compileall src\vnvoice
uv run pytest -q  # cần uv sync --extra test
uv run vnvoice
```

Cài thêm OCR: `uv sync --extra ocr`; cài **Tesseract OCR (language vie)** và **Poppler** riêng trên Windows, thêm vào PATH. Cài **FFmpeg** vào PATH để xuất MP3, đổi tốc độ, normalize, ghép nhiều định dạng.

## Tính năng có mã xử lý

- TTS văn bản dài: chia đoạn 500–900 ký tự, ưu tiên ranh giới câu; nếu câu quá dài sẽ chia ở khoảng trắng. Từng WAV và progress.json nằm tại `%LOCALAPPDATA%\VNVoice\projects\<id>`. Chạy lại với cùng văn bản/giọng/cấu hình để dùng lại các WAV đã hoàn thành. Tác vụ chưa có nút dừng riêng, không có queue đa tác vụ.
- Ghép WAV có fallback Python khi cùng định dạng PCM; FFmpeg cho đầu vào khác nhau và thay đổi tốc độ. Xuất MP3 cần FFmpeg.
- Giọng tham chiếu: zero-shot VieNeu, không fine-tuning. Nghe file mẫu bằng trình phát mặc định Windows; gắn nhãn trong DB.
- Tài liệu PDF text, DOCX, EPUB, TXT; OCR PDF scan qua phụ thuộc tùy chọn.
- Audiobook xuất WAV theo chương được nhận diện bằng tiêu đề Chương/Chapter/Phần/Part (heuristic).
- SRT theo thời lượng từng file WAV (độ dài đoạn chính xác, **không** căn chỉnh từng từ); SRT ước lượng vẫn có.
- Dự án lưu voice/speed/chunk_size; lịch sử công việc lưu SQLite.
- API localhost, API key tùy chọn qua `VNVOICE_API_KEY`; khi bind mạng ngoài, API key bắt buộc. Ví dụ PowerShell: `$env:VNVOICE_API_KEY='một-chuỗi-bí-mật-dài'` rồi `uv run vnvoice-api`.

## Chưa hoàn thiện / cần tích hợp thêm

- **Fine-tuning VieNeu thực sự**: chưa có backend training được xác nhận tương thích; tab Dataset chỉ kiểm tra/manifest.
- **Forced alignment từng từ**: chưa tích hợp mô hình alignment; SRT dựa trên thời lượng WAV của từng đoạn.
- **Hàng đợi, hủy/tạm dừng trong GUI, phần trăm tiến trình trực tiếp**: chưa có; GUI xử lý một tác vụ tại một thời điểm, pipeline lưu trạng thái để chạy lại.
- **Kiểm thử SDK VieNeu**: chỉ kiểm tra adapter và cú pháp Python; chưa chạy inference thực tế trong Windows/ONNX. Tùy phiên bản SDK có thể cần điều chỉnh tham số `infer`/`save`.
- **OCR**: cần cài Tesseract/Poppler bên ngoài; chưa xác minh chạy trên máy đích.
- **Không có bảo đảm chia đúng câu tuyệt đối**: văn bản thiếu dấu câu và từ cực dài là trường hợp ngoại lệ.

## An toàn dữ liệu

Không xóa thư mục `%LOCALAPPDATA%\VNVoice`; sao lưu trước khi nâng cấp. Không mở API ra Internet công khai nếu chưa có TLS/reverse proxy và cấu hình bảo mật thích hợp.


---

## README_V3_1.md

# VNVoice Studio 3.1 – Nâng cấp giao diện & xem trước

## Mới
- Trình phát audio **trong ứng dụng** với play/pause/stop, thanh thời gian và waveform WAV (dựa trên soundfile).
- Đếm ký tự, đếm đoạn, cửa sổ **xem trước toàn bộ đoạn** trước khi tổng hợp.
- Hàng đợi TTS trong phiên giao diện; nút yêu cầu dừng sau đoạn đang xử lý.
- Tự tải audio hoàn tất vào trình phát; nhấp đúp lịch sử để nghe lại.
- `training_bridge.py`: kiểm tra manifest và cầu nối lệnh huấn luyện bên ngoài do người dùng cấu hình. **Không bao gồm backend fine-tuning VieNeu.**

## Cài đặt
Giải nén, mở PowerShell tại thư mục `VNVoice` chứa `pyproject.toml`:
```powershell
uv sync
uv run vnvoice
```
Chạy kiểm tra: `uv sync --extra test; uv run pytest -q`.

## Giới hạn
- Không xác nhận VieNeu inference chạy được trên Windows khi chưa thử trên máy đích.
- Queue chỉ duy trì trong phiên ứng dụng; đoạn TTS đã xong vẫn lưu trên ổ đĩa để chạy lại.
- Dừng là cooperative cancellation, có thể phải đợi đoạn TTS hiện tại hoàn tất.
- Forced alignment theo từng từ và fine-tuning tích hợp chưa có; không quảng cáo là hoàn thiện.
- MP3, thay đổi tốc độ, chuẩn hóa âm lượng cần FFmpeg; OCR cần Tesseract và Poppler.


---

## README_V3_2.md

# VNVoice Studio 3.2 — Large Document & Personalization

## Cài đặt

```powershell
cd G:\VNVoice_Studio_3.2_Source\VNVoice
uv sync
uv run vnvoice
```

Nếu đường dẫn giải nén khác, chạy trong thư mục có `pyproject.toml`.

## Nâng cấp

- Tab **Tài liệu** phân tích file ở luồng nền, chỉ hiển thị tối đa 12.000 ký tự đầu tiên trong ô xem trước. Thống kê số ký tự, danh sách chương. Tài liệu DOCX được đọc theo từng đoạn và có thể lấy văn bản trong bảng; không hỗ trợ đảm bảo nội dung textbox/hình ảnh.
- **Xuất theo chương**: mỗi chương xuất WAV hoặc MP3 (MP3 cần FFmpeg trong PATH). Các đoạn TTS được lưu theo hash văn bản/giọng/tham số và tái sử dụng khi chạy lại. Thư mục audiobook chứa `audiobook.json` ghi trạng thái.
- **Cài đặt**: Sáng/Tối, màu chữ dạng mã hex, hình nền PNG/JPG/BMP, thư mục giọng, thư mục xuất, thư mục audiobook. Lưu trong `%LOCALAPPDATA%\VNVoice\settings.json`.
- Trình nghe và xem trước waveform tiếp tục dùng QMediaPlayer/QtMultimedia.

## Cảnh báo và giới hạn

- Không bảo đảm chất lượng giọng VieNeu hay tốc độ CPU khi chạy sách lớn; cần thử 1 chương trước.
- File DOCX có thể rất lớn; một chương quá dài vẫn được giữ trong bộ nhớ khi chuyển thành audio, không tải toàn bộ sách vào ô soạn thảo.
- Không có chức năng di chuyển tự động các file đã lưu từ thư mục cũ sang thư mục mới.
- Thiết lập **thư mục giọng** dành cho vị trí lưu mới, nhưng bộ quản lý giọng của bản cũ vẫn dùng đường dẫn mặc định; cần tích hợp DB và sao chép/migration dữ liệu để đổi thư viện giọng thực sự.
- Fine-tuning VieNeu và forced alignment từng từ chưa tích hợp. Các tác vụ khác ngoài audiobook chưa có hàng đợi bền vững.
- Để dừng audiobook, bấm **Dừng sau đoạn hiện tại**. Để tiếp tục, chọn lại file, cùng giọng và cùng thông số rồi bấm **Xuất theo chương**.
- Khi chạy lại, mỗi chương được kiểm tra và dùng lại các đoạn đã tổng hợp; việc ghép WAV vẫn thực hiện lại.

## Kiểm thử

`uv sync --extra test` rồi `uv run pytest -q`. Test tự động không thay thế kiểm thử GUI và VieNeu inference trên Windows.


---

## README_V3_3.md

# VNVoice Studio 3.3 — Hội thoại & Phụ đề có gắn giọng

## Tính năng bổ sung

- **Hội thoại:** nhập `Nhân vật: lời thoại`, tự phân tích danh sách nhân vật sau 0,5 giây, chọn giọng thư viện theo từng nhân vật bằng bảng hai cột, nghe thử giọng tham chiếu, tạo WAV từng câu, ghép WAV và tùy chọn MP3/SRT.
- **Phụ đề:** chế độ transcript thuần (mỗi dòng một câu, một giọng) hoặc chế độ nhiều nhân vật; chọn giọng từng nhân vật; xuất WAV + SRT với mốc thời gian theo độ dài audio đã tạo.
- **Lưu tiến độ:** mỗi phiên lưu `session.json` và các `line_*.wav` trong thư mục theo dấu vân tay nội dung, giọng, file mẫu và cỡ đoạn. Chạy lại cùng cấu hình để tận dụng file WAV đã hoàn thành. Nút dừng yêu cầu ngừng **sau câu đang xử lý**.
- **Giao diện:** thanh điều hướng tab bên trái, các bước thao tác rõ ràng, phân vai tự cập nhật, chọn thư mục xuất, nghe trước, thông báo tình trạng.
- **Xuất MP3:** chỉ khi có FFmpeg; WAV và SRT theo từng câu không yêu cầu FFmpeg nếu các đoạn WAV đồng định dạng.

## Cài đặt Windows 11

Giải nén ZIP; mở PowerShell trong thư mục `VNVoice` chứa `pyproject.toml`:

```powershell
uv sync
uv run vnvoice
```

Kiểm tra mã nguồn và bài test:

```powershell
uv sync --extra test
uv run pytest -q
```

## Giới hạn quan trọng

- Chưa thể khẳng định **100% tính năng** hoạt động: giao diện Windows, VieNeu ONNX, các model tải từ mạng và FFmpeg phải được kiểm thử trực tiếp trên máy đích.
- SRT theo **thời lượng từng câu**, không phải forced alignment từng từ, không tự nhận dạng lời nói từ audio có sẵn.
- Fine-tuning VieNeu chưa có backend huấn luyện tương thích tích hợp; tab Dataset là quản lý và xuất manifest.
- Hàng đợi chung vẫn lưu trong bộ nhớ phiên chạy; phần phiên Hội thoại/Phụ đề có checkpoint riêng.
- Thư mục giọng tùy chọn trong Cài đặt chưa tự di chuyển thư viện cũ.
- Tính năng tạo nhiều giọng sử dụng tham chiếu zero-shot; chất lượng phụ thuộc giọng mẫu và engine.

## Định dạng đầu vào

Hội thoại và Phụ đề có nhân vật:

```
Lan: Xin chào!
Nam: Chào Lan!
```

Phụ đề không có nhân vật:

```
Xin chào!
Đây là phần tiếp theo.
```

Để nghe thử, hãy đăng ký giọng tại tab Clone giọng / Thư viện trước. Giọng mặc định VieNeu không có file tham chiếu để phát mẫu.


---

## README_V3_4.md

# VNVoice Studio 3.4 — GUI layout repair

Based on VNVoice Studio 3.3. Changes:

- Replaced rotated `QTabWidget.West` navigation with fixed-width `QListWidget` sidebar and `QStackedWidget` content.
- Conversation, Subtitle and Settings pages use scroll containers so controls are not crushed on shorter displays.
- Improved speaker table row height, minimum height and voice-combobox contrast.
- Made audio player collapsible to reclaim vertical workspace.
- Made task progress state explicit: running, completed, or failed. Queue label refreshes when worker thread stops.
- Removed opaque background behind brand title and subtitle.

## Install (Windows 11)

Extract ZIP; open PowerShell inside the **VNVoice** folder containing `pyproject.toml`:

```powershell
uv sync
uv run vnvoice
```

Run tests:

```powershell
uv sync --extra test
uv run pytest -q
```

**Important:** automated tests cover existing Python logic; this archive has not been visually tested on Windows/PySide6 or end-to-end with VieNeu ONNX. Back up your voice library and settings before changing versions.


---

## README_V3_5.md

# VNVoice Studio 3.5 — giao diện nâng cấp

## Thay đổi
- Thứ tự điều hướng: Tạo giọng, Clone giọng, Hội thoại, Phụ đề, Tài liệu, Audio, Thư viện giọng, Hàng loạt, API, Dataset, Dự án & lịch sử, Cài đặt.
- Mọi trang có vùng cuộn riêng để hạn chế cắt nội dung ở độ phân giải nhỏ hoặc tỷ lệ hiển thị Windows cao.
- Bảng gán giọng và vùng nhập lời thoại có chiều cao ổn định, không chiếm hết không gian.
- Nút bấm có trạng thái hover/pressed/focus và hiệu ứng đổ bóng chuyển động nhẹ (~170ms).
- Thanh phát audio mặc định thu gọn, mở bằng nút "Trình phát âm thanh".

## Chạy
Mở PowerShell trong thư mục có pyproject.toml:

    uv sync
    uv run vnvoice

## Kiểm tra

    uv sync --extra test
    uv run pytest -q

Đã kiểm tra cú pháp và 21 bài kiểm tra Python trên môi trường phát triển. Chưa kiểm tra hiển thị thực tế với PySide6/Windows hoặc suy luận VieNeu trên máy người dùng.


---

## README_V3_6.md

# VNVoice Studio 3.6 – AI Character Director Hybrid

## Chạy trên Windows

Giải nén ZIP; mở PowerShell tại thư mục `VNVoice` chứa `pyproject.toml`:

```powershell
uv sync
uv run vnvoice
```

## Tab Đạo diễn AI

1. Mở một chương DOCX/TXT/MD/EPUB hoặc dán văn bản vào ô nguồn.
2. Bấm **Phân tích offline**. Ứng dụng phân đoạn lời thoại theo cặp dấu ngoặc kép; đoạn còn mơ hồ được để **Chưa xác định**.
3. Sửa tên người nói trực tiếp ở bảng phân đoạn, chọn giọng từ thư viện trong bảng nhân vật.
4. Bấm **Lưu dự án** để lưu vào SQLite; nhập cùng mã chương để mở lại. Các giọng được lưu theo tên nhân vật và dùng lại cho chương tiếp theo.
5. (Tùy chọn) Điền API endpoint tương thích OpenAI Chat Completions, model và API key, rồi bấm AI hỗ trợ câu mơ hồ. AI chỉ được chọn nhân vật trong danh sách đã phát hiện. API key không được lưu vào SQLite.
6. Kiểm tra những lời thoại chưa xác định và bấm **Tạo audiobook**. Dùng VieNeu hiện có để xuất WAV/SRT, MP3 cần FFmpeg.

## Giới hạn cần biết

- Phân tích offline dựa trên dấu ngoặc kép và cụm “tên nhân vật nói/hỏi/đáp...”. Truyện không có dấu thoại hoặc cách viết phức tạp có thể cần chỉnh thủ công.
- Dấu ngoặc kép dùng để nhấn mạnh thuật ngữ cũng có thể bị nhận nhầm là lời thoại.
- API suy luận là **tùy chọn** và chỉ hoạt động khi endpoint/model/API key hợp lệ. Không có bảo đảm AI gán đúng mọi câu.
- Chưa có tự động hợp nhất biệt danh, sơ đồ quan hệ, xử lý batch 1.000 chương bằng một nút, hay forced alignment phụ đề từng từ.
- Cơ chế TTS dựa trên `studio_sessions.render_session` hiện có; chưa xác minh thực tế trên Windows/VieNeu SDK tại môi trường xây dựng.
- Với tài liệu cực dài, nên tách chương ở tab Tài liệu trước khi chuyển sang Đạo diễn AI; không đưa toàn bộ bộ truyện vào một lần phân tích.
- API bên ngoài nhận một phần nội dung truyện và tên nhân vật khi người dùng chủ động bật. Không gửi tác phẩm có hạn chế chia sẻ khi chưa được phép.

## Kiểm tra

```powershell
uv sync --extra test
uv run pytest -q
```


---

## README_V4_1.md

# VNVoice Studio 4.1 — Dialogue Sync Patch

Based on VNVoice 4.0 source. Changes:
- Speaker column widened and review labels localized.
- Manual edits to the speaker cell update in-memory segment speaker/review/method immediately. Save Project persists changes to SQLite.
- AI results show number of suggested assignments; suggestions are marked `AI đề xuất` and are not silently confirmed.
- Scroll to first AI suggestion, show informative message when no suggestions are produced.
- AI is optional; existing narrator fallback remains available.

**Important**: Only recognized existing characters are eligible for AI speaker assignment. Add/confirm character names first. If the provider returns HTTP 429, check API quota and retry later. No actual API or Windows GUI runtime tests were performed in this environment.

Validation: `PYTHONPATH=src python -m pytest -q` (39 passed); `python -m compileall -q src`.


---

## README_V4_2.md

# VNVoice Studio 4.2 – Manual Dialogue UI patch

- Removes the AI suggestion button from Dialogue Director. Offline parsing, manual assignment, and audiobook remain available.
- Keeps manual speaker editing with a high-DPI-safe QLineEdit delegate and taller rows.
- Moves the **local REST API information panel** into Settings. This is distinct from third-party API provider configuration, which remains in Settings for compatibility.
- Fine-tuning is **NOT** implemented: Dataset tab scans audio/transcripts and exports a CSV manifest only. `training_bridge.py` supports explicit external trainer invocation but does not include a VieNeu trainer.
- Batch tab loads TXT/CSV (`text` column) and synthesizes one WAV per nonempty line. It is not a long-form audiobook orchestrator.
- Back up `%LOCALAPPDATA%\VNVoice` before installing. Python syntax validation does not establish Windows GUI or VieNeu inference success.


---

## README_V4_3.md

# VNVoice Studio 4.3 – Smart Audiobook Studio

Nâng cấp từ bản 4.2. Giữ lại TTS VieNeu, clone, thư viện, tài liệu, phụ đề, phân vai offline, quản lý nhân vật, xuất audio và dự án.

## Giao diện 6 khu vực
1. Tạo giọng
2. Clone & Thư viện
3. Sách & Tài liệu (gồm Phụ đề)
4. Đạo diễn truyện (phân vai offline và hội thoại nhập sẵn tên nhân vật)
5. Studio âm thanh (gồm Dự án & lịch sử)
6. Cài đặt (gồm API cục bộ dưới Nâng cao)

Đã loại bỏ tab Hàng loạt khỏi giao diện và bỏ cấu hình AI Character Director khỏi Cài đặt. Không còn nút gợi ý người nói bằng AI. Mã phân tích API cũ vẫn có thể tồn tại trong thư viện nội bộ để tránh phá vỡ dự án cũ nhưng không được gọi từ giao diện. Những khóa API đã lưu trong Windows Credential Manager không bị xóa tự động.

## Cài đặt
Trong PowerShell, tìm `pyproject.toml` rồi chạy `uv sync --python 3.11` và `uv run vnvoice`.

## Giới hạn
Bản này tập trung tổ chức lại giao diện và loại bỏ thành phần không cần thiết. Chưa có hệ thống hàng đợi audiobook mới, fine-tuning thực sự, hoặc kiểm thử tương tác GUI Windows và suy luận ONNX. Các chức năng batch TTS cấp API vẫn có trong mã nguồn để giữ tương thích.


---

## RELEASE_11.5_README.md

# VNVoice Studio 11.5.0 — integration foundation (source preview)

**Status: developer preview, NOT a fully integrated or production-ready 11.5 release.**

Based on supplied 10.8.4 source. Existing features and dependencies remain. This delivery includes:

- Version/title 11.5.0.
- `task_supervisor.py`: persistent background task runner with cooperative cancellation, checkpoint, failure handling and 100% only on successful completion. **Not yet wired into all existing GUI workflows**; it is an opt-in API for new tasks. Native-model hard termination is not implemented.
- `job_manager.py`: guarded final progress update.
- `timing_precision.py`: non-destructive comparison of subtitle cues against **verified, already matched** speech intervals. This is not automatic forced alignment and does not claim to fix ASR inaccuracies.
- `vnvoice-timing-audit`: CLI for timing diagnostics and manual SRT offset adjustment.
- Added regression tests for the above; 9 targeted tests passed in the development environment.

## Run on Windows (PowerShell)

```powershell
cd VNVoice
uv sync
uv run vnvoice
uv run python -m pytest -q tests/test_v115_core.py
```

For timing audit, create `speech.json` containing one `[start_ms, end_ms]` pair per subtitle cue, in matching order:

```powershell
uv run vnvoice-timing-audit example.srt --speech-json speech.json
uv run vnvoice-timing-audit example.srt --shift-ms 150 --output example_delayed.srt
```

A positive shift delays subtitles. The original file is not overwritten by the documented command.

## Remaining work for a production 11.5

1. Wire all TTS/Whisper/Gemini/FFmpeg UI jobs to the supervisor and ensure real progress/cancellation.
2. Integrate acoustic forced alignment, speaker confidence/DER evaluation and full GUI waveform controls.
3. Rework adaptive layouts and visually test 760x540, 1366x768, 1920x1080 and high-DPI scaling.
4. Audit all model licenses and test a real offline portable build on Windows 11.
5. Run full tests with optional AI dependencies, sample media and user acceptance scenarios.

Do not market this preview as a finished 11.5 commercial release.


---

## RELEASE_12.3.18.md

# VNVoice Studio 12.3.18 — Workspace Geometry Repair

This source update addresses the large unused area below the subtitle removal editor.

- Removed the splitter's fixed 565 px maximum height.
- Removed the root spacer that reserved the remainder of the tab as blank space.
- Allowed the video preview to consume the available workspace height; the timeline and navigation stay directly below it.
- Kept the inspector's export action near the other controls; remaining space is below the action, not between controls.
- Preserved OCR, FFmpeg delogo, OpenCV, live seek, and draggable/resizable subtitle mask.

Run from the `VNVoice` folder:

    uv sync --extra ocr
    uv run vnvoice

Verification: Python compilation and static layout regression checks were run in the build environment. PySide6 was unavailable in that environment, so interactive GUI tests on Windows 11 remain necessary. Test with window resize, 125%/150% scaling, and a loaded video before replacing your working installation.


---

## RELEASE_12.3.22.md

# VNVoice Studio 12.3.22 — Workspace Stability Patch

Based on the supplied 12.3.21 source. This is a focused stability update, **not** a complete implementation of the R&D roadmap.

## Changes
- Subtitle-removal workspace now gives the central splitter expanding space and places its inspector in an independently scrollable pane, reducing clipping when vertical space is constrained.
- Subtitle-region pixel fields clamp to source-video dimensions when metadata is available; manual changes are synchronized with the preview selection.
- Switching video sources clears stale preview requests/cache, resets the timeline and re-probes dimensions.
- Source duration is checked for non-finite values before configuring timeline bounds.
- Export validates source existence, prevents source overwrite, checks output directory and confirms overwriting existing output files.
- Project metadata version updated to 12.3.22.

## Verification and limitations
- Python compileall passed on all package source modules.
- Static regression checks passed for this patch.
- **Not run on Windows/PySide6**: Qt dependencies are unavailable in the packaging environment. Please verify GUI geometry on Windows 11, especially at 100%, 125%, 150% and 200% display scaling.
- AI engine quality, performance benchmarks, packaging into a self-contained EXE and full workflow testing are outside this patch.

## Run
From `VNVoice` directory, use `uv sync` and `uv run vnvoice` (online dependencies as configured by the original project). Keep the original installation and models as a backup.


---

## RELEASE_12.3.26.md

# VNVoice Studio 12.3.26 — UI layout and Screen OCR removal

- Removed Screen OCR button, dialog launcher and `screen_subtitle_ocr.py`.
- Kept OCR on **video source files** for hard-subtitle detection/removal.
- Reworked the removal workspace to consume available height: preview expands; timeline and navigation remain directly below preview; inspector scrolls independently.
- Kept source/output controls and existing processing engines.

## Verification
- Python syntax compiled successfully.
- Source-level assertions verify Screen OCR has no remaining references in application source.
- Windows PySide6 visual and functional tests are still required; this build is not certified for all DPI/resolutions.


---

## RELEASE_12.3.31.md

# VNVoice Studio 12.3.31 — Smart Subtitle Removal Balanced

Based on VNVoice Studio 12.3.30. Preserves existing TTS, video, library, and subtitle functionality.

## Changes
- Added fourth subtitle removal method: `Thông minh · Cân bằng (OCR lấy mẫu)`.
- Sample OCR at 2-second intervals (configurable in Python), restricted to a user-selected region. OCR input is downscaled to <=960 px width.
- Reuse detected text boxes between sample points; OpenCV Telea inpaint only those boxes. This avoids invoking Tesseract for every video frame, but can miss short captions or leave artifacts at transitions.
- Added `Xem thử trước / sau · Cân bằng` button for one frame at the current timeline position.
- Progress events emitted during video frame processing and status during audio mux/verification; the mux stage has no numeric percentage.
- Temp output is validated with FFprobe before atomic replace; original video is never overwritten.
- Cooperative cancellation while processing and during FFmpeg mux.

## Requirements
- `uv sync --extra ocr` plus local Tesseract executable and language packs (`chi_sim`, `eng` by default), FFmpeg and FFprobe.
- CPU-only compatible. Actual performance depends on video resolution, OCR language packs and hardware.

## Known limitations
- This is spatial inpainting, not temporal video restoration. Reusing boxes between samples may remove nearby background in intervals without text. OCR may miss stylized captions. Sampling cannot guarantee exact time boundaries.
- Audio is remuxed; some unusual audio codecs/containers may fail with stream copy.
- Video is re-encoded twice by the current safe implementation, so the speed benefit is mainly from reduced OCR calls, not optimal encoding throughput.
- Preview compares a single frame, not an entire clip.
- Full end-to-end GUI and video benchmark on Windows 11 was not available in this environment.


---

## RELEASE_12_3_8.md

# VNVoice Studio 12.3.8 — Batch Media Audit

Incremental source upgrade from 12.3.7. This is **not** the complete proposed 13.0 UI redesign or a verified Windows portable release.

## New
- `vnvoice-batch-audit` CLI to inspect multiple audio/video files with existing ffprobe-based Smart Media Inspector.
- Deterministic file ordering, recursive option, file count safety cap, per-file error isolation.
- Optional atomic JSON report output; read-only inspection of source media.

## Usage (PowerShell in VNVoice directory)
```powershell
uv run vnvoice-batch-audit "D:\Videos" --recursive --output "D:\Videos\media_report.json"
uv run vnvoice-batch-audit "D:\Videos\sample.mp4"
```
Requires ffprobe on PATH, or `--ffprobe` to specify the executable. Exit status 0=all files inspected, 1=one or more failed, 2=invalid input or setup.

## Verification
- New batch tests: 4 passed.
- Combined targeted suite: 8 passed, 2 failed. Both failures are legacy tests in `test_subtitle_dubbing61.py` expecting speech to extend past the available subtitle/video timeline; the newer timing policy refuses such truncation/overflow. **Do not treat these tests as fixed.**
- Not validated on Windows or with real-world models and videos.

## Pending
- Resolve dubbing timecode policy/test disagreement with explicit non-truncation strategy.
- Integrate batch audit into GUI, then refactor main.py and task supervisor.
- Full regression suite, Windows UI testing, offline packaging and model verification.


---

## RELEASE_NOTES_12_3_34_FFMPEG_ONLY.md

# VNVoice Studio 12.3.34 — FFmpeg-only Subtitle Removal

## Đã thay đổi
- Tab Xóa phụ đề: loại bỏ lựa chọn OCR + OpenCV và Cân bằng OCR lấy mẫu.
- Mặc định chế độ Tự động · Cân bằng (FFmpeg): nếu nguồn có luồng phụ đề mềm, sao chép video/âm thanh và bỏ phụ đề; nếu không, sử dụng vùng chọn thủ công với FFmpeg delogo.
- Xóa các nút quét OCR trên timeline và tự tìm vùng chữ khỏi Tab Xóa phụ đề.
- Xem thử trước/sau qua FFmpeg PNG, không cần OpenCV/Pillow/Tesseract.
- Dùng cơ chế hủy, tiến trình, kiểm tra đầu ra và xuất tệp tạm sẵn có.
- Giữ nguyên OCR PDF và các chức năng khác của ứng dụng.

## Giới hạn
- FFmpeg delogo không phải AI inpainting; vùng phức tạp có thể mờ. Không tự phát hiện chính xác vùng phụ đề cứng: người dùng phải kéo vùng vàng.
- Chế độ Tự động ưu tiên bỏ phụ đề mềm nếu có luồng phụ đề; trường hợp đồng thời có phụ đề cứng cần chọn FFmpeg delogo thủ công.
- Không khẳng định xóa sạch phụ đề cứng trên mọi video.
- Chưa kiểm thử trực tiếp GUI trên Windows 11; không có số đo hiệu năng trên CPU Windows 16 GB.

## Kiểm thử
- `PYTHONPATH=src pytest -q tests/test_subtitle_removal_1234.py`: 3 passed trên môi trường Linux có FFmpeg.
- Video tổng hợp có audio: preview PNG, xuất delogo và kiểm tra luồng audio/video.
- Video MKV có luồng SRT: loại bỏ subtitle và giữ video/audio.

## Chạy trên Windows 11
Tại thư mục `VNVoice` chạy `uv run vnvoice` như trước; cần FFmpeg và FFprobe trên PATH hoặc cấu hình VNVOICE_FFMPEG_BIN.


---

## RELEASE_NOTES_12_3_35.md

# VNVoice Studio 12.3.35 — FFmpeg Job Reliability

## Thay đổi thực tế
- Tiếp tục dùng FFmpeg-only cho Tab Xóa phụ đề; không tái đưa OCR/OpenCV vào pipeline xóa phụ đề.
- Hủy tác vụ phản hồi ngay cả khi FFmpeg không xuất thêm dòng tiến trình: thread đọc stdout và vòng kiểm tra cancel mỗi 150 ms.
- Giới hạn chờ dừng FFmpeg 2 giây trước khi buộc kết thúc.
- Kiểm tra số luồng âm thanh đầu ra bằng số luồng âm thanh nguồn; kiểm tra thời lượng đầu ra (sai số tối đa 1% hoặc 1.5 giây).
- Giữ xuất tệp tạm rồi thay thế nguyên tử, không phá đầu ra cũ nếu hủy/thất bại.
- Bổ sung kiểm thử hủy trước tác vụ, hủy giữa tác vụ, bảo toàn audio và duration.

## Giới hạn
- Chưa triển khai Temporal Subtitle Removal/AI video inpainting. Phụ đề cứng vẫn xử lý bằng FFmpeg delogo, có thể gây mờ nền.
- Chưa xác minh giao diện Windows 11 thực tế; chưa có benchmark CPU Windows 16 GB.
- OCR dành cho tính năng khác của ứng dụng vẫn được giữ nguyên.

## Kiểm thử
`PYTHONPATH=src pytest -q tests/test_subtitle_removal_1234.py tests/test_subtitle_removal_1235.py` — 6 passed trên Linux với FFmpeg, video tổng hợp có âm thanh.

## Chạy
Trong thư mục VNVoice: `uv run vnvoice`


---

## RELEASE_NOTES_12_4_0.md

# VNVoice Studio 12.4.0 — FFmpeg Workspace Foundation

Based on 12.3.35 source. This is an incremental stability/UI release, not neural or temporal video inpainting.

- FFprobe source analysis button shows subtitle/audio stream counts and resolution. Burned-in subtitle presence cannot be inferred from stream metadata.
- Removed the nested inspector scroll area in the subtitle removal workspace.
- Resizable side-by-side comparison dialog maintains image aspect ratio.
- FFmpeg pipeline retains safe cancellation, temporary output and atomic publication.
- Cleaned up progress reader thread on completion; enlarged muxing queue.
- Added four FFmpeg-backed regression tests with generated sample video, audio, preview and cancellation.

## Known limitations
- Hard subtitles are still processed by FFmpeg delogo and may blur the background.
- No OCR is used by the active subtitle removal path. Other OCR features remain in the source for compatibility.
- Pause/resume and temporal reconstruction are NOT implemented in this release.
- Linux FFmpeg tests are not a substitute for Windows 11 PySide6 GUI validation.

Run: `uv run vnvoice` from the VNVoice folder. Tests: `uv run pytest tests/test_subtitle_1240.py`.


---

## RELEASE_NOTES_12_4_1.md

# VNVoice Studio 12.4.1 — Temporal Median Experiment

## Changes
- Added an **opt-in** FFmpeg temporal-median mode to the source-subtitle-removal tab.
- The temporal filter is applied only to the selected crop, composited over the original frame.
- Kept automatic soft-subtitle removal, lossless stream copy, manual FFmpeg delogo, cancellation, output validation and atomic publish unchanged.
- Before/after preview supports the experimental mode; GUI displays a confirmation warning.
- No OCR or OpenCV is used in this pipeline.

## Important limitations
Temporal median is **not** true background reconstruction or neural inpainting. Static burned-in text can remain visible; moving backgrounds and scene cuts can produce ghosting. Preview short sections before exporting long videos. This mode does not automatically detect text or select a mask. The existing delogo mode remains the reliable fallback.

## Verification
Run `PYTHONPATH=src pytest -q tests/test_subtitle_removal_1235.py tests/test_temporal_1241.py` from the VNVoice directory. Integration tests generate real FFmpeg video and verify audio retention, preview PNG output, cancellation, and duration. GUI rendering on Windows 11 has not been tested in this Linux environment.


---

## RELEASE_NOTES_12_4_2.md

# VNVoice Studio 12.4.2 — Adaptive Temporal Gate

- Thêm chế độ **Thông minh · Tự chọn Temporal / delogo**.
- Phân tích tối đa 5 khung hình ROI qua FFmpeg, dùng NumPy đánh giá biến thiên thời gian; không dùng OCR hoặc OpenCV.
- Ưu tiên delogo khi vùng quá tĩnh, chuyển động mạnh, video ngắn hoặc không đủ dữ liệu.
- Giữ nguyên chế độ Temporal thử nghiệm và FFmpeg delogo thủ công.
- Preview cũng dùng cùng thuật toán lựa chọn.
- Tín hiệu hủy được kiểm tra giữa các lần lấy mẫu.

**Lưu ý:** Đây là heuristic thận trọng, không phải AI inpainting có bù chuyển động; Temporal median không đảm bảo xóa được chữ cố định. Cần kiểm tra preview trước khi xuất. Chưa có benchmark Windows 11 thực tế.


---

## RELEASE_NOTES_12_5_0.md

# VNVoice Studio 12.5.0 — UI & Core Architecture (incremental)

Based on 12.4.2 Adaptive Temporal source. This release deliberately preserves the existing TTS, voice cloning, audiobook, subtitle, video and job pipelines; it is **not** a full rewrite.

## Implemented
- Updated main window and header version to 12.5.0, and made product header represent the full studio rather than subtitle removal.
- Added Ctrl+K workspace command palette with accent-insensitive Vietnamese search and common English aliases.
- Added Ctrl+1…Ctrl+9 quick navigation across all nine workspace sections. Ctrl+B remains sidebar toggle.
- Added current workspace name in persistent status bar.
- Added screen-aware geometry clamping after restoring window state, for monitor disconnects and resolution changes.
- Introduced independent, Qt-free `workspace_core.py` for testable navigation and geometry policies.
- Kept existing workspace splitter persistence, settings, task cancellation and all previous processing modules.

## Tests
- `PYTHONPATH=src python -m pytest -q tests/test_workspace_1250.py tests/test_adaptive_1242.py`: 7 passed on Linux.
- `python -m compileall -q src/vnvoice`: syntax verification.
- GUI runtime NOT tested on Windows 11: PySide6 is unavailable in the build environment. Do not interpret the above as full GUI regression coverage.

## Known limitations / next steps
- Existing individual page layouts are not all redesigned. Some widgets still use fixed geometry and legacy styles.
- Ctrl+K is a two-step text prompt + result selection, not a custom overlay.
- No new global job engine or pause/resume mechanism is claimed in this release.
- Benchmark on target Windows 11 CPU-only 16 GB remains pending.


---

## RELEASE_NOTES_12_5_1.md

# VNVoice Studio 12.5.1 — TTS & Voice Studio

Source base: VNVoice Studio 12.5.0.

## Changes
- TTS long-form pipeline verifies existing WAV chunks before reusing checkpoints; malformed chunks are regenerated.
- Existing progress manifest is read and its completion count retained when the input key and chunk list match.
- TTS cancellation checked before merging and before publishing final audio.
- Final WAV/MP3 is staged and atomically published after validating its duration; previous output is protected from failed merges/transcodes.
- Fixed `shutil_copy` accepting `str` paths as well as Path objects.
- Clone Voice tab shows reference duration and file size, with an advisory for the recommended 3–8 second reference clip.
- TTS chunk count tooltip clarifies it is an estimate.
- Updated window title to 12.5.1.
- Existing video, subtitle, library, voice and navigation modules retained.

## Tests
- `PYTHONPATH=src python -m pytest -q tests/test_tts_voice_1251.py tests/test_adaptive_1242.py` — 6 passed.
- `PYTHONPATH=src python -m pytest -q tests/test_pipeline_v3.py tests/test_workspace_1250.py` — 9 passed.
- `python -m compileall -q src/vnvoice` — passed.

## Limitations
- Synthesis test uses a stub voice engine and WAV fixtures, not the VieNeu neural model.
- Qt GUI has not been visually exercised on Windows 11.
- No full regression suite or benchmark on a 16 GB CPU-only Windows machine was run.
- A failure after final file replacement but before DB logging can still leave completed audio with a failed job record.


---

## RELEASE_NOTES_12_5_2.md

# VNVoice Studio 12.5.2 — Subtitle & Media Studio

Source base: VNVoice Studio 12.5.1.

## Changes
- Extended read-only subtitle quality audit with negative/invalid timecodes, out-of-order cues, overlaps, overly short durations, multi-line readability, excessive CPS, and adjacent duplicates.
- Quality dialog now reports separate error, warning and informational counts and the first 50 diagnostics.
- Media inspector recommendation no longer instructs users to use OCR for hard subtitles; advises manual region selection and preview.
- Kept existing subtitle editor, timecode adjustment, dubbing, speaker casting, FFmpeg media operations, TTS, voice library and workspace code.
- Updated window branding to 12.5.2.

## Limitations
- This is a targeted subtitle/media reliability increment, not a full visual redesign or new speech-alignment model.
- No Windows 11 GUI or hardware performance benchmark was available in the build environment.
- The existing FFmpeg-based subtitle removal and experimental temporal modes remain unchanged.


---

## RELEASE_NOTES_12_5_3.md

# VNVoice Studio 12.5.3 — Library & Automation

## Changes
- Read-only voice-library reconciliation plan (`plan_voice_library_sync`) for add/repair/remove/missing entries.
- Explicit confirmation before manual synchronization removes missing voice registrations.
- Automatic refresh no longer deletes missing voice registrations silently.
- Missing/unavailable library folder is not interpreted as an empty library.
- JobStore adds `resumable()` for paused/interrupted/failed jobs and `request_cancel()` for cooperative cancellation state changes.
- Application title updated to 12.5.3; existing TTS, subtitle and video pipelines retained.

## Limitations
- Resume/retry eligibility is recorded, but automatic restart of every job type is not implemented.
- `request_cancel` records cancellation state; actual worker/process termination remains the responsibility of the owning runner.
- GUI has not been visually validated on Windows 11 in this environment.
- Previous dubbing regression failures are not fixed in this release.


---

## RELEASE_NOTES_12_6_0.md

# VNVoice Studio 12.6.0 — Stability & Performance

Base: 12.5.3. Focus: backward-compatible subtitle dubbing and safer output.

- Fixed four previously failing dubbing regression tests: audio-only rendering without a target video now preserves every utterance sequentially and a 250ms ending buffer.
- Explicit target_duration_ms keeps strict video-locked alignment and refuses overlong speech rather than truncating it.
- Verify output WAV frame count before atomic replacement and clean partial files.
- Added tests covering both paths.
- Preserved TTS, library, UI and subtitle features from 12.5.3.

Known limitations: No real VieNeu inference or Windows 11 GUI validation in this Linux test environment. The audio-only tail is deliberate compatibility behavior, not an exact video duration. No complete CPU/RAM benchmark or Windows portable build performed.


---

## RELEASE_NOTES_12_6_1.md

# VNVoice Studio 12.6.1 — Full Application Quality

Based on 12.6.0; preserves existing workflows and source modules.

## Implemented
- Corrected version identity across application title, header and package metadata (previous GUI still displayed 12.5.3 and package metadata 12.4.0).
- Added offline read-only quality audit `uv run vnvoice-quality --json`, checking syntax and presence of essential modules, ffmpeg/ffprobe consistency and optional Python dependencies without loading AI models.
- Added five automated tests for successful checks, missing/invalid modules, CLI JSON output and version consistency.

## Validation in this environment
- Full pytest: 249 passed, 1 skipped, 9 failed. 8 failures are the same legacy source-string/layout tests observed in 12.6.0; one additional legacy test hard-codes package version 12.4.0 and now fails because metadata is corrected. Do not interpret these as verified GUI failures or as proven harmless; real GUI validation is pending.
- GUI runtime on Windows 11, VieNeu model inference, CPU/RAM benchmarks and Portable packaging have NOT been performed.

## Run
- `uv run vnvoice`
- `uv run vnvoice-quality --json`

This is a quality/diagnostic maintenance release, not a fully certified stable build.


---

## RELEASE_NOTES_12_6_2.md

# Archived documentation

This historical document is superseded by `RELEASE_NOTES_13_1.md`. See the current installation and model instructions there.


---

## RELEASE_NOTES_12_6_3.md

# VNVoice Studio 12.6.3 — Precision Speech Synchronization

## Changes
- Recognition UI now offers Fast, Balanced (default), and Precise audio-boundary inspection.
- After faster-whisper transcription, a CPU-only PCM energy check conservatively delays captions whose first sustained energy begins later than the predicted word timestamp.
- Per-cue limits: 320 ms Balanced, 550 ms Precise. Fast retains Whisper timecodes.
- Never shifts cues earlier; preserves text, end times and existing explicit global-offset controls.
- Skips uncertain regions including high background-energy cases; no OCR/OpenCV, cloud or new model dependencies.

## Important limitations
- Energy onset is not phoneme-level forced alignment and cannot reliably distinguish music, noise and speech. Some early subtitles will remain early, and some sound effects may be mistaken for speech. Review with video and adjust timecodes manually when needed.
- No Windows 11 GUI visual run or actual Whisper model inference was performed in this build environment.
- Python 3.11 is the intended runtime (audioop dependency).

## Verification
- `PYTHONPATH=src pytest -q tests/test_precision_sync_1263.py tests/test_subtitle_ai49.py tests/test_asr_sensitivity93.py tests/test_subtitle_media_1252.py`: 13 passed.
- Python compileall: pass.


---

## RELEASE_NOTES_13_0.md

# VNVoice Studio 13.0.0 — Engine Safety Foundation

## Implemented and verifiable in this source package
- Fixed Windows `WinError 5` from the progress.json update path in `speaker_worker.py`: unique temporary files, retry on locked destination, and best-effort reporting that cannot abort diarization.
- Added `vnvoice-engine-check` command for offline, non-invasive package/tool inventory. It does **not** claim models have been loaded or tested.
- Added optional PowerShell installer with dry-run and safeguards against automatic upgrades of Torch/Torchaudio. Pyannote, SpeechBrain, VieNeu need separate dependency planning.
- Preserved existing GUI, TTS, ASR, media, library and subtitle code from 12.6.3.
- Added unit tests for progress reporting, including simulated Windows file lock.

## Not implemented / not certified
- Pyannote Community-1 integration into GUI and licensed model distribution.
- WhisperX forced alignment, stable-ts integration, and actual Vietnamese accuracy benchmark.
- Isolated engine environments wired into GUI for all engines.
- Windows 11 CPU-only inference tests, model downloads, end-to-end smoke test, and portable commercial installer.

Do not market this source archive as a fully certified commercial release. See ROADMAP_13_0.md.


---

## RELEASE_NOTES_13_1.md

# VNVoice Studio 13.1 — SpeechBrain Edition

Source-based upgrade of 13.0. WeSpeaker is removed from runtime source, GUI and health checks. Existing subtitle, TTS and media tools are retained.

## Windows 11 installation (Python 3.11, uv)

1. Back up your current installation and project data. Extract this archive into a **new** directory.
2. Run `INSTALL_13_1.bat` (requires internet, uv, CPU wheels). The installer stops on error. It does not install optional VieNeu or OCR dependencies.
3. Run `INSTALL_MODELS_13_1.bat --model speechbrain`. Optionally `--model whisper-small` or `--model whisper-medium`. `--model all` may consume substantial disk space and download time.
4. Run `VERIFY_13_1.bat --inference` to test real CPU speaker embedding. Requires downloaded model.
5. Run `RUN_13_1.bat`.

## Caveats

- Model weights, FFmpeg binaries, Python and packages are **not included** in this source ZIP.
- CPU runtime on the user's Windows machine has not been certified here. Import and inference verification scripts are supplied.
- `speechbrain/spkrec-ecapa-voxceleb` produces embeddings for speaker clustering, not true-gender identification. Gender voice-group estimates remain heuristic, with uncertainty and manual correction.
- Existing documentation and historical test reports may mention WeSpeaker; they are historical, not active functionality.
- For a genuinely offline distribution, install and download models on an online staging machine and verify all workloads with network disabled before packaging.
- The installation script intentionally does not automatically uninstall packages from an existing `.venv`; use a fresh folder/environment.


---

## RELEASE_NOTES_13_2.md

# VNVoice Studio 13.2 — Smart Speaker Engine (source release)

- Removes WeSpeaker as a selectable or executable engine; no dependency on it in active source code.
- Default SpeechBrain ECAPA-TDNN cue-based clustering retained.
- Adds optional pyannote Community-1 diarization with separate Python environment, CPU inference, and model downloader.
- Adds installation, model download and import verification scripts.
- Preserves the existing GUI, TTS, ASR, subtitle, and media processing source files.

## Verification limitations

Tests in the build environment cover source compilation and dependency-independent unit tests. Full Windows GUI, pyannote Community-1 gated model inference, SpeechBrain inference, VieNeu TTS, and FFmpeg media regression have not been run on the target Windows PC. A successful library check does not establish model readiness. Do not overwrite a known-working installation before validation.


---

## RELEASE_NOTES_13_3_1.md

# VNVoice Studio 13.3.1 — Pyannote Progress & Recovery

Built on 13.3. Focused maintenance update; no new ASR or WhisperX engine.

## Fixes
- During opaque pyannote inference, the UI refreshes elapsed time every five seconds while the stage remains unchanged. The percentage remains the honest stage marker rather than pretending to measure frames.
- The pyannote worker writes a best-effort heartbeat every ten seconds and reports 90% only after inference returns, 95% while saving, 100% after the result file is written.
- Existing guarded subprocess cancellation, timeouts, Windows process-tree termination and per-job engine logs remain in place.

## Important
- On Windows a virtualenv `python.exe` can launch its base Python interpreter as a child. That process tree alone does not prove a broken environment or duplicate inference.
- Large CPU-only videos can remain in the inference stage for a long time. Heartbeats do not guarantee forward progress. The user may cancel the job.
- The package contains source and tests, not model weights. Full pyannote inference on Windows 11 and the real Qt UI have not been validated in this build environment.
- WhisperX is not installed or integrated by this patch.

## Upgrade
Install in a NEW folder, retaining the old environment and models separately. Use the existing INSTALL.bat / VERIFY.bat / RUN.bat. See VERIFY_13_3_1.bat for targeted checks.


---

## ROADMAP_13_0.md

# VNVoice Studio 13.0 — Remaining work for commercial release
1. Capture baseline on Windows 11 16GB CPU and confirm original 12.6.3 regression tests.
2. Package per-engine Python environments and pin lockfiles; never force-upgrade torch globally.
3. Integrate Faster-Whisper Medium / Large-v3 Turbo model selection and INT8 benchmarking.
4. Add pyannote Community-1 as optional gated model, with licensing/access review; keep SpeechBrain offline fallback.
5. Add stable-ts timing alignment and optional WhisperX only after verifying Vietnamese alignment checkpoint.
6. Validate VieNeu ONNX inference, long-form chunk checkpoints, voice similarity and clipping.
7. Preserve FFmpeg-only subtitle removal; verify input and output with FFprobe and visual QA.
8. Benchmark Vietnamese audio with reference transcripts, speaker IDs and human-reviewed word boundaries.
9. Ship signed installer, licenses/attribution, model manifest, offline bundle and rollback only after Windows acceptance.


---

## SPEECHBRAIN_WINDOWS_FIX_10.8.1.md

# VNVoice Studio 10.8.1 — SpeechBrain Windows symlink fix

The SpeechBrain worker now sets `local_strategy=LocalStrategy.COPY` in `EncoderClassifier.from_hparams(...)`. This avoids requiring Windows Developer Mode or administrator privileges to create model-cache symlinks.

Extract into a **new folder** and run `uv sync --python 3.11 --extra subtitle_offline --extra speaker_diarization --extra tts_vieneu`, then `uv run --no-sync vnvoice`. A network connection may be needed on the first model download.

This is a targeted source fix, not a full Windows runtime validation. If a previous partial download is corrupted, remove only the SpeechBrain model cache folder selected by the application and retry.


---

## STABLE_CORE_10.7.md

# Archived documentation

This historical document is superseded by `RELEASE_NOTES_13_1.md`. See the current installation and model instructions there.


---

## docs/CHANGELOG.md

# Changelog

## 13.3 – Stability and Project Cleanup

- Consolidated historical UPGRADE documents into docs/archive; generated development index.
- Archived TEST_RESULTS files under reports/test_results without changing their contents.
- Added model status checker with explicit dependency/model/inference states and safe token handling.
- Fixed pyannote isolated-environment verification logic in VERIFY_13_3.
- Added stable installer, verifier, model and launch entrypoints; legacy scripts retained for compatibility.

## Earlier releases

See `DEVELOPMENT_HISTORY.md` and root `CHANGELOG.md`.


---

## docs/DEVELOPMENT_HISTORY.md

# VNVoice Studio - Development history

Original upgrade documents are retained without edits in `docs/archive/`.

- [UPGRADE_6.0.md](archive/UPGRADE_6.0.md)
- [UPGRADE_8.4.md](archive/UPGRADE_8.4.md)
- [UPGRADE_10.1_AUDIT.md](archive/UPGRADE_10.1_AUDIT.md)
- [UPGRADE_4.6.md](archive/UPGRADE_4.6.md)
- [UPGRADE_5.2.md](archive/UPGRADE_5.2.md)
- [UPGRADE_9.5_UI_LAYOUT.md](archive/UPGRADE_9.5_UI_LAYOUT.md)
- [UPGRADE_12.3.23.md](archive/UPGRADE_12.3.23.md)
- [UPGRADE_9.6.md](archive/UPGRADE_9.6.md)
- [UPGRADE_12.3.12.md](archive/UPGRADE_12.3.12.md)
- [UPGRADE_3.8.md](archive/UPGRADE_3.8.md)
- [UPGRADE_8.6.md](archive/UPGRADE_8.6.md)
- [UPGRADE_5.7.md](archive/UPGRADE_5.7.md)
- [UPGRADE_3.9.md](archive/UPGRADE_3.9.md)
- [UPGRADE_9.4.md](archive/UPGRADE_9.4.md)
- [UPGRADE_6.2.md](archive/UPGRADE_6.2.md)
- [UPGRADE_4.9.md](archive/UPGRADE_4.9.md)
- [UPGRADE_12_3_7_README.md](archive/UPGRADE_12_3_7_README.md)
- [UPGRADE_10.2.md](archive/UPGRADE_10.2.md)
- [UPGRADE_5.4.md](archive/UPGRADE_5.4.md)
- [UPGRADE_6.1.md](archive/UPGRADE_6.1.md)
- [UPGRADE_9.1.md](archive/UPGRADE_9.1.md)
- [UPGRADE_5.3.md](archive/UPGRADE_5.3.md)
- [UPGRADE_5.9.md](archive/UPGRADE_5.9.md)
- [UPGRADE_8.3_DURATION_FIX.md](archive/UPGRADE_8.3_DURATION_FIX.md)
- [UPGRADE_10.3_HOTFIX.md](archive/UPGRADE_10.3_HOTFIX.md)
- [UPGRADE_4.5.md](archive/UPGRADE_4.5.md)
- [UPGRADE_10.8.3_TIMECODE_LIBRARY.md](archive/UPGRADE_10.8.3_TIMECODE_LIBRARY.md)
- [UPGRADE_5.1.md](archive/UPGRADE_5.1.md)
- [UPGRADE_12_3_29.md](archive/UPGRADE_12_3_29.md)
- [UPGRADE_8.0_STATUS.md](archive/UPGRADE_8.0_STATUS.md)
- [UPGRADE_10.5_INPUT_UX.md](archive/UPGRADE_10.5_INPUT_UX.md)
- [UPGRADE_9.3_ASR.md](archive/UPGRADE_9.3_ASR.md)
- [UPGRADE_9.9_README.md](archive/UPGRADE_9.9_README.md)
- [UPGRADE_10_NEMOTRON.md](archive/UPGRADE_10_NEMOTRON.md)
- [UPGRADE_10.7.1_STABILITY.md](archive/UPGRADE_10.7.1_STABILITY.md)
- [UPGRADE_4.7.md](archive/UPGRADE_4.7.md)
- [UPGRADE_4.0.md](archive/UPGRADE_4.0.md)
- [UPGRADE_6.4.md](archive/UPGRADE_6.4.md)
- [UPGRADE_8.9.md](archive/UPGRADE_8.9.md)
- [UPGRADE_6.3.md](archive/UPGRADE_6.3.md)
- [UPGRADE_4.8.md](archive/UPGRADE_4.8.md)
- [UPGRADE_12_3_14_LIVE_TIMELINE.md](archive/UPGRADE_12_3_14_LIVE_TIMELINE.md)
- [UPGRADE_12_0_1_README.md](archive/UPGRADE_12_0_1_README.md)
- [UPGRADE_8.2_AUDIO_UI.md](archive/UPGRADE_8.2_AUDIO_UI.md)
- [UPGRADE_9.0.md](archive/UPGRADE_9.0.md)
- [UPGRADE_12.3.10.md](archive/UPGRADE_12.3.10.md)
- [UPGRADE_5.0.md](archive/UPGRADE_5.0.md)
- [UPGRADE_10.8.4_SPEAKER_MODES.md](archive/UPGRADE_10.8.4_SPEAKER_MODES.md)
- [UPGRADE_8.5_AUDIT.md](archive/UPGRADE_8.5_AUDIT.md)
- [UPGRADE_6.6.md](archive/UPGRADE_6.6.md)
- [UPGRADE_10.4.md](archive/UPGRADE_10.4.md)
- [UPGRADE_4.4.md](archive/UPGRADE_4.4.md)
- [UPGRADE_9.2_SPEAKER_CASTING.md](archive/UPGRADE_9.2_SPEAKER_CASTING.md)
- [UPGRADE_6.5.md](archive/UPGRADE_6.5.md)
- [UPGRADE_9.7_TIMECODE_DIRECTOR.md](archive/UPGRADE_9.7_TIMECODE_DIRECTOR.md)
- [UPGRADE_5.8.md](archive/UPGRADE_5.8.md)


---

## docs/archive/UPGRADE_10.1_AUDIT.md

# VNVoice Studio 10.1 - Audit and focused patch

## Implemented
- Preflight Sherpa ONNX file presence before enqueuing diarization; no wasted extraction for missing weights.
- Smart fallback asks permission before Nemotron; checkpoint presence does NOT imply inference works.
- Preflight Nemotron checkpoint presence before enqueuing.
- Whisper FFmpeg subprocess uses CREATE_NO_WINDOW on Windows and checks WAV output.
- Optional branding paths: assets/branding/app.ico, app.png, logo.png; window and taskbar icons loaded if present.
- Window title updated to 10.1.

## Not yet implemented / needs testing
- Logo rendering in header and PyInstaller --icon packaging.
- Model download/validation and actual Sherpa/Nemotron CPU inference.
- Consolidating all error dialogs; a failed worker can still trigger a generic error dialog.
- True per-stage progress reporting and cancellation for model inference.
- Full regression testing on Windows 11, video codecs, long videos, TTS and subtitle export.
- Global CREATE_NO_WINDOW for other subprocess modules.

## Installation
1. Extract the ZIP. cd to VNVoice folder.
2. uv sync --python 3.11 (add extras defined by pyproject.toml).
3. uv run --no-sync python -m py_compile src/vnvoice/main.py
4. uv run --no-sync vnvoice

The ZIP contains source code, NOT pretrained model weights.


---

## docs/archive/UPGRADE_10.2.md

# VNVoice Studio 10.2 — sửa phân vai và preview

## Đã sửa
- Thiếu mô hình Sherpa: hiển thị trạng thái trên giao diện, không hiện hộp thoại fallback lặp lại.
- Không nhầm lẫn checkpoint Nemotron với khả năng chạy inference; chạy Nemotron bằng nút riêng và xác nhận.
- Khi phân vai lỗi, tránh thêm hộp thoại lỗi chung trùng lặp; ghi log lỗi.
- Preview: nhấp một lần Play/Pause; nhấp đúp mở/đóng toàn màn hình; Space, Esc, Left/Right trong toàn màn hình.
- Giữ một QMediaPlayer khi chuyển fullscreen để bảo toàn vị trí phát.

## Chưa hoàn tất
- Chưa có bộ trọng số Sherpa được kiểm thử tương thích; không thể tự tạo segmentation.onnx/embedding.onnx.
- Nemotron chưa được kiểm thử inference trên Windows CPU 16GB.
- Chưa kiểm thử GUI thực tế trên Windows; cần chạy smoke test trước khi đóng gói.
- Chưa hoàn thiện checkpoint video dài, thanh tiến độ thực, portable offline và kiểm thử toàn bộ phân hệ.

## Cài đặt
```powershell
cd G:\VNVoice_Studio_10.2\VNVoice
$env:UV_LINK_MODE='copy'
uv sync --python 3.11
uv run --no-sync vnvoice
```


---

## docs/archive/UPGRADE_10.3_HOTFIX.md

# VNVoice Studio 10.3 — Gemini 429 / Phân vai phản hồi

- Gemini: xử lý 429 riêng, retry giới hạn, Retry-After, phân biệt 401/403/404/5xx.
- Sherpa: khi nhấn thủ công và thiếu model, hiển thị rõ các file thiếu và thư mục; không còn nút bấm im lặng.
- Nemotron: báo rõ checkpoint thiếu; không tự tải hay tự chạy mô hình nặng.
- Lỗi tác vụ phân vai: không ẩn thông báo lỗi thực thi.

**Chưa giải quyết**: không kèm trọng số Sherpa/Nemotron; không bảo đảm Nemotron chạy trên CPU Windows. Gemini 429 do hạn mức máy chủ không thể sửa bằng mã nguồn; cần chờ quota hoặc thay đổi giới hạn tài khoản. Chưa có resume dịch từng batch sau khi đóng ứng dụng.

Cài: cd G:\VNVoice_Studio_10.3\VNVoice; uv sync --python 3.11; uv run --no-sync vnvoice


---

## docs/archive/UPGRADE_10.4.md

# VNVoice Studio 10.4 — UI / Sherpa / Session Recovery

## Đã sửa
- Nút X sau ba ô Video gốc, Thuyết minh, Phụ đề: QToolButton 36x34, hiệu ứng hover đỏ nhẹ, tooltip, vô hiệu hóa khi trống; không xóa file gốc.
- Sherpa-ONNX 2.x: lấy các đoạn từ OfflineSpeakerDiarizationResult.sort_by_start_time(), thay vì lặp trực tiếp đối tượng kết quả.
- Tự lưu phiên video/phụ đề mỗi 30 giây và khi đóng cửa sổ: đường dẫn, phụ đề trong bảng (bao gồm nhãn người nói, tọa độ), vị trí phát. Ghi file JSON bằng os.replace để giảm nguy cơ hỏng file.
- Khi mở lại ứng dụng, hỏi khôi phục bản lưu (không tự ghi đè).
- Tiêu đề cửa sổ cập nhật 10.4.

## Giới hạn quan trọng
- Chưa có checkpoint/resume tác vụ AI Whisper, Nemotron, Gemini hay render; tự lưu chỉ lưu phiên biên tập.
- Không kiểm thử được GUI/FFmpeg/Sherpa trên máy Windows của người dùng. Cần kiểm tra sau khi cài.
- Bản ZIP mã nguồn không bao gồm trọng số AI, .venv, FFmpeg.
- Khôi phục phiên không tự phát lại video hoặc khởi động lại tác vụ AI.

## Cài đặt
Giải nén thư mục VNVoice vào G:\\VNVoice_Studio_10.4\\VNVoice, sao chép models từ bản cũ nếu cần.
PowerShell:

    cd "G:\\VNVoice_Studio_10.4\\VNVoice"
    $env:UV_LINK_MODE="copy"
    uv sync --python 3.11
    uv run --no-sync vnvoice

File tự lưu: %USERPROFILE%\\VNVoiceStudio\\recovery\\video_session.json


---

## docs/archive/UPGRADE_10.5_INPUT_UX.md

# VNVoice Studio 10.5 — Source input UX patch

- The three source fields now use a small, subtle trailing X inside the field.
- X is visible only when a path exists; Browse stays as the sole external action.
- Existing confirmation and cleanup semantics are preserved: video removal resets the session; subtitle removal clears loaded cues; files on disk are never deleted.
- The source file is based on the supplied 10.4 archive. No diarization or task-manager behavior was modified.
- Tested with Python AST and compile only, not runtime PySide6 GUI on Windows.


---

## docs/archive/UPGRADE_10.7.1_STABILITY.md

# Archived documentation

This historical document is superseded by `RELEASE_NOTES_13_1.md`. See the current installation and model instructions there.


---

## docs/archive/UPGRADE_10.8.3_TIMECODE_LIBRARY.md

# VNVoice Studio 10.8.3 — Timecode & Library Sync

## Timecode
- Nhận dạng Whisper tiếp tục dùng word timestamps; không khẳng định chính xác tuyệt đối đến từng âm tiết.
- Tab Nhận dạng & Dịch sub có **Bù lệch phụ đề** (-1500 đến +1500 ms, bước 50 ms). Số dương làm phụ đề xuất hiện muộn hơn.
- Bấm **Áp dụng vào phụ đề hiện tại** để dịch toàn bộ timecode đang có. Nếu chạy nhận dạng mới, giá trị bù được áp dụng cho kết quả mới; không bấm áp dụng lần nữa nếu không muốn bù hai lần.
- Thử +100 đến +200 ms khi nhận thấy phụ đề xuất hiện sớm tương đối đồng đều. Với lệch thay đổi theo từng câu, cần hiệu chỉnh riêng câu hoặc căn chỉnh âm thanh sâu hơn.

## Thư viện giọng
- Tự quét mỗi 12 giây và đồng bộ khi có thay đổi file WAV, MP3, FLAC, OGG ở cấp đầu của thư mục đã cấu hình.
- File mới được đăng ký vào SQLite; mục trỏ đến file đã xóa trong chính thư mục quản lý sẽ được gỡ khỏi SQLite (không xóa bất kỳ file nào).
- Giọng tham chiếu ngoài thư mục quản lý không bị tự động xóa, kể cả khi tạm mất kết nối ổ đĩa.
- Nếu thư mục thư viện không tồn tại/không truy cập được, không xóa danh sách. Bản này chưa quét thư mục con.

## Kiểm thử
- 5 bài kiểm thử về bù timecode, đồng bộ thư viện và ASR đạt.
- Chạy bộ kiểm thử rộng: 60 đạt, 1 lỗi legacy `test_long_line_preserves_tail` do kỳ vọng TTS vượt timecode không tương thích chính sách căn khớp hiện tại.
- Chưa kiểm thử trực tiếp PySide6, Whisper hoặc FFmpeg trên Windows 11.


---

## docs/archive/UPGRADE_10.8.4_SPEAKER_MODES.md

# Archived documentation

This historical document is superseded by `RELEASE_NOTES_13_1.md`. See the current installation and model instructions there.


---

## docs/archive/UPGRADE_10_NEMOTRON.md

# VNVoice Studio 10.0 — Nemotron 3 experimental CPU integration

## What is included
- Sherpa-ONNX primary diarization engine.
- Nemotron 3 diarization real local inference code (Transformers backend), loaded only after explicit UI confirmation.
- Local model downloader, CPU PyTorch/Transformers installer, no pyannote Community-1 dependency.
- Windows FFmpeg diarization subprocess configured to hide its console window.
- Existing Smart Fallback/QSettings UI retained.

## Install on Windows 11 (ONLINE)
Run PowerShell in VNVoice project root:

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
.\portable_build\install_nemotron.ps1
uv run --no-sync vnvoice
```

## Verify
```powershell
uv run --no-sync python -c "from vnvoice.speaker_diarization import nemotron_ready; print(nemotron_ready())"
```
`True` means only that local checkpoint files were found, not that inference works.

## Limitations
NVIDIA officially recommends Linux with NVIDIA GPU for Nemotron 3. This experimental Transformers adapter is NOT validated on Windows CPU-only and may be extremely slow, run out of memory, or encounter API incompatibilities. Audio over 5 minutes is explicitly rejected by the Nemotron adapter; there is no streaming cache support in this release. The model weights are downloaded separately (not included in this ZIP). The PyInstaller output is not guaranteed portable/offline; test on the target machine. The UI may still include old version labels in secondary pages. Additional FFmpeg subprocesses elsewhere in the project may still show a console window. Avoid claiming a fully verified distribution.


---

## docs/archive/UPGRADE_12.3.10.md

# VNVoice Studio 12.3.10 — OCR Auto Discovery

- Auto-discover Tesseract from PATH, standard Windows install folders, VNVOICE_TESSERACT, and bundled tools/tesseract.
- Validate executable via `--version` and list installed OCR languages.
- OCR language selector in Visual Inspector GUI; visible engine status and indeterminate busy indicator.
- Default graceful fallback: when OCR is unavailable or languages are missing, still extract video frames and save a report with warnings.
- Strict CLI mode `--strict-ocr` returns an error instead.
- Existing CLI: `uv run vnvoice-visual-inspector video.mp4 --ocr --ocr-lang chi_sim+eng`.
- GUI: `uv run vnvoice-visual-gui`.

## Limitations

This is a sampled-frame OCR evidence tool. It does not automatically prove that subtitles are burned into the video or remove them. Windows UI execution and full regression suite were not verified in this environment. No Tesseract binaries or language models are bundled.


---

## docs/archive/UPGRADE_12.3.12.md

# VNVoice Studio 12.3.12 — Subtitle Locator (source update)

## Included
- Multi-sample OCR candidate locator: 5 frames around selected timestamp.
- Tesseract executable auto discovery and chi_sim+eng language check through existing tesseract_runtime.
- Grayscale/equalized/Otsu preprocessing; PSM 6 and 11, conservative confidence filtering.
- Suggested subtitle region in native source pixel coordinates, with manual confirmation.
- OCR processing submitted through existing application task queue; UI status feedback.
- Compact X/Y/Width/Height controls; reduced preview maximum height.
- Four locator geometry tests and existing Visual Inspector tests.

## Limitations
- Candidate detection is not a guarantee that text is a subtitle. OCR can miss stylized subtitles and misidentify scene text.
- Video delogo and OpenCV inpainting are not temporal AI reconstruction; review before export.
- No Windows GUI end-to-end validation in this environment.
- Existing unrelated regression failures have not been resolved in this update.

## Launch
From the VNVoice directory: `uv sync --extra ocr` then `uv run vnvoice`.
Open subtitle removal, choose video, click Xem khung hình, then Phát hiện vùng chữ · OCR nhiều khung hình. Confirm or drag the region before exporting.


---

## docs/archive/UPGRADE_12.3.23.md

# VNVoice Studio 12.3.23 — Subtitle workspace geometry correction

- Prevent the subtitle-removal splitter from consuming all available vertical space.
- Keep preview height tied to actual frame aspect ratio (16:9 before loading), capped at 560 px.
- Anchor the timeline and navigation directly below the preview.
- Keep independent inspector scrolling.
- Preserve all existing processing engines and UI controls.

## Validation
Python syntax and archive integrity are checked. Qt runtime layout verification on Windows is still required.


---

## docs/archive/UPGRADE_12_0_1_README.md

# VNVoice Studio 12.0.1 – Offline ASR preflight hotfix

## Implemented
- Preflight before enqueuing Whisper: verify `model.bin`, `config.json`, `tokenizer.json` for selected model.
- Missing model dialog: **Tải mô hình**, **Chọn mô hình khác**, **Hủy**. Download is explicitly confirmed a second time.
- `subtitle_ai.transcribe_video` now always uses a verified local path and `local_files_only=True`; no implicit model download.
- `AUDIT_PORTABLE_12.py`: read-only packaging readiness diagnostic, writes `PORTABLE_AUDIT_REPORT.json`.

## Not implemented / not validated
- Download byte-level progress is not yet implemented: the existing asynchronous task remains without a trustworthy total-byte percentage. Do not interpret general task progress as download progress.
- Confidence-calibrated diarization and overlapping speech detection, full engine-wide measured progress, UI/task architecture refactor are not implemented.
- Python, FFmpeg and large model weights are NOT bundled in this source ZIP. Portable Offline is NOT ready until audited with actual runtime/assets.
- Windows clean-machine test has NOT been performed. Linux syntax compilation does not validate GUI or native libraries.

## Install
1. Back up your current `src/vnvoice/main.py` and `subtitle_ai.py`.
2. Copy the two patched files from this archive to the same relative paths in your current 12.0 source tree (or use the full source tree as a separate installation).
3. Start normally; select an offline model in the subtitle tab. The application will ask before any download.
4. Run `\.venv\Scripts\python.exe AUDIT_PORTABLE_12.py` from PowerShell to inspect offline package readiness (nonzero exit means not ready).


---

## docs/archive/UPGRADE_12_3_14_LIVE_TIMELINE.md

# VNVoice Studio 12.3.14 — Live Timeline / Compact Subtitle Removal

## Changes
- The subtitle-removal timeline now automatically requests the frame at the selected second. The old manual 'Xem khung hình' button is no longer required.
- 110ms debounce prevents launching a decode for every intermediate slider position.
- FFmpeg frame extraction is performed by QRunnable in QThreadPool; QPixmap is created only on the UI thread.
- Request generation IDs prevent stale frames from replacing newer frames.
- A small bounded cache (24 frames) avoids repeated decoding during back-and-forth scrubbing.
- Splitter-based UI with video/timeline/navigation on the left and processing mode, region controls, OCR and export on the right.
- The yellow region remains movable and resizable; native video coordinates remain authoritative.

## Installation
Run `uv sync --extra ocr` then `uv run vnvoice` from the VNVoice directory.

## Verification and limitations
Python syntax compilation passed. Targeted pytest: 4 passed, 1 skipped. Windows 11 interactive GUI, long video performance, full regression suite and export quality are NOT verified in this environment.
The timeline samples whole seconds; subsecond scrubbing and filmstrip thumbnails are not yet implemented.


---

## docs/archive/UPGRADE_12_3_29.md

# VNVoice Studio 12.3.29 — Responsive Workspace Stability Patch

Based on the complete 12.3.28 source archive.

## Changes
- Subtitle removal workspace no longer caps the splitter at 600 pixels or inserts an expanding blank spacer.
- Preview and inspector now expand vertically with the workspace.
- Preview widget no longer gets a fixed height from the parent resize event; source frames are letterboxed by the existing renderer.
- TaskSupervisor.submit accepts an optional `verify_output(context, payload, result)` callback.
- Only an explicit verifier returning `True` sets `output_verified=True`; failure marks the job failed. Legacy jobs still complete without claiming verification.

## Verification
- Python compileall for the source tree: PASS.
- Layout source assertions: PASS.
- Job completion / verified / failed verification cases: PASS.

## Limitations
- GUI runtime and real media/model processing not tested in this Linux environment. Windows 11 GUI validation remains required.
- This is a targeted stabilization release, not the full proposed 13.0 redesign.

## Run on Windows
```powershell
cd VNVoice
uv sync
uv run vnvoice
```


---

## docs/archive/UPGRADE_12_3_7_README.md

# VNVoice Studio 12.3.7 — Source maintenance and Smart Media Inspector

This is an **incremental source update**, not a fully certified VNVoice Studio 13.0 release.

## Delivered
- Corrected project package version from 12.3.5 to 12.3.7.
- Added offline read-only media inspector (`vnvoice-inspect`) powered by FFprobe.
- Distinguishes silent video from video with audio; reports embedded subtitle tracks, codecs, duration, and suggested next workflows.
- Does not falsely claim hard subtitles are absent when there is no subtitle stream. Hard subtitle detection requires frame sampling and OCR.
- Four automated tests for the new inspector.

## Run (PowerShell, from VNVoice folder)
`uv run --no-sync python -m vnvoice.smart_media_inspector "D:\\Videos\\sample.mp4"`

Optional report: `uv run --no-sync python -m vnvoice.smart_media_inspector "D:\\Videos\\sample.mp4" --output media_report.json`

## Not delivered or verified
- No full 13.0 UI redesign or end-to-end AI pipeline rebuild.
- No Windows portable executable or bundled models in this archive.
- Windows GUI, long-video performance, and all legacy tests require verification on the target Windows environment.

Keep a backup of the existing installation, model files, and voice library. Do not overwrite a working installation before validation.


---

## docs/archive/UPGRADE_3.8.md

# VNVoice Studio 3.8 — Manual First

- AI là tùy chọn; có thể tạo audiobook ngay khi lời thoại còn chưa xác định.
- Mặc định, lời thoại chưa xác định được đọc bằng giọng người kể chuyện; không bỏ sót nội dung.
- Chọn dòng trong bảng phân vai, chọn nhân vật và nhấn Gán người nói cho dòng chọn.
- Có thể gán hàng loạt tất cả câu chưa xác định cho một nhân vật.
- Chế độ nghiêm ngặt vẫn có thể bật nếu muốn chặn xuất khi chưa duyệt hết.
- Bảng chọn giọng tăng chiều cao hàng để tránh chữ và combobox chồng lấn.
- AI Gemini/OpenAI vẫn giữ nguyên, chỉ chạy khi bấm yêu cầu.

Kiểm thử tự động không thay thế thử GUI và inference VieNeu trên Windows.


---

## docs/archive/UPGRADE_3.9.md

# VNVoice Studio 3.9 — UX, voice library, API secrets

## Changes
- Tạo giọng: QTextEdit chỉ nhận plain text, loại bỏ màu font nhúng từ Word/HTML; màu tùy chọn không đủ tương phản tự động quay về màu dễ đọc.
- Hợp nhất sidebar "Hội thoại" và "Đạo diễn AI" thành **Hội thoại & Đạo diễn AI**, có hai chế độ con. Giữ các nút, dữ liệu và xử lý cũ của cả hai chế độ.
- Đăng ký giọng mới dùng `voice_dir` trong settings.json (trước đây luôn dùng thư mục mặc định).
- Khi đổi `voice_dir`, hỏi người dùng có sao chép toàn bộ file giọng đã đăng ký và cập nhật SQLite hay không; không xóa file gốc, không ghi đè file đích.
- Tab Cài đặt có thể lưu khóa OpenAI/Gemini trong hệ thống lưu mật khẩu của OS thông qua `keyring`, không lưu trong settings.json. Có thể xóa khóa đã lưu. Nếu không lưu, ứng dụng hỏi khóa khi cần.

## Windows setup
```
uv sync --python 3.11
uv run vnvoice
```

## Caveats
- Đổi thư mục giọng: nếu không sao chép, giọng cũ vẫn tham chiếu đường dẫn gốc trong SQLite. Không xóa thư mục cũ cho tới khi đã di chuyển và kiểm tra.
- Nếu OS keyring không khả dụng, lưu khóa sẽ báo lỗi; bạn vẫn có thể nhập khóa mỗi lần phân tích.
- Đổi tên file giọng bên ngoài ứng dụng sẽ làm sai đường dẫn SQLite; ứng dụng chưa tự quét và nhập file mới.
- Không có kiểm thử giao diện PySide6 trên Windows và không chạy mô hình VieNeu thực tế trong môi trường xây dựng.


---

## docs/archive/UPGRADE_4.0.md

# VNVoice Studio 4.0 – Offline Director & Library Sync

Nâng cấp trực tiếp từ mã nguồn VNVoice 3.9. Đây là bản nguồn để thử nghiệm trên Windows, **chưa được kiểm thử chạy VieNeu hoặc PySide6 thực tế trên Windows**.

## Đã thay đổi

- Bộ lọc offline bảo thủ hơn: từ chối nhiều cụm từ chung thường bị nhầm thành tên nhân vật, ví dụ `một dị năng giả`, `một trong số chúng`, `Đúng như lời cô`.
- AI chỉ là tùy chọn: vẫn cho phép gán thủ công hoặc xuất lời thoại chưa xác định bằng giọng người kể chuyện (chế độ `narrator` của phiên bản trước).
- Gợi ý AI theo lô (mặc định 5 câu, tối đa 30 câu mỗi lượt); giới hạn khoảng nghỉ giữa các yêu cầu; khi HTTP 429, thử lại theo `Retry-After` hoặc exponential backoff. Quota hết vẫn cần người dùng kiểm tra nhà cung cấp.
- Thư viện giọng: `Quét lại thư mục` và `Đồng bộ đường dẫn`. Quét thư mục cấu hình, tự đăng ký file audio mới, sửa đường dẫn của bản ghi bị mất file nếu tìm thấy đúng tên file trong thư mục mới. Không xóa bản ghi cũ, không di chuyển file khi quét.
- Khi lưu cấu hình thư mục giọng, tự quét và làm mới thư viện. Nếu chọn sao chép file từ thư mục cũ, cơ chế cũ vẫn giữ nguyên.
- Giữ lại quản lý nhân vật thủ công, Gemini/OpenAI, thư viện giọng, TTS, xuất audio từ 3.9.

## Giới hạn quan trọng

- Phân tích offline không thể nhận diện chính xác mọi người nói trong tiểu thuyết. Luôn kiểm duyệt trước khi xuất audiobook.
- Nếu file cũ vẫn tồn tại ở vị trí khác, quét thư mục mới không tự chuyển bản ghi đó (để tránh thay đổi dữ liệu ngoài ý muốn). Hãy chọn sao chép trong Cài đặt hoặc chuyển dữ liệu và cập nhật đường dẫn có chủ đích.
- Lệnh `uv sync` cần Internet cho các gói chưa có cache; model VieNeu có thể nằm ở Hugging Face cache ngoài `.venv`.
- Không kiểm thử trực tiếp kết nối API trả phí hoặc model ONNX trên máy người dùng.

## Cài đặt

```powershell
$project = Get-ChildItem 'D:\tool\VNVoice_Studio_4.0' -Recurse -File -Filter pyproject.toml | Select-Object -First 1
Set-Location $project.DirectoryName
uv sync --python 3.11
uv run vnvoice
```

## Kiểm tra

```powershell
uv sync --python 3.11 --extra test
uv run pytest -q
```

**Sao lưu trước** `%LOCALAPPDATA%\VNVoice` và các thư mục giọng đang lưu ở nơi khác. Không xóa phiên bản 3.9 trước khi tạo thử audio thành công.


---

## docs/archive/UPGRADE_4.4.md

# VNVoice Studio 4.4 – Professional Workspace

Nâng cấp từ 4.3.

- Sidebar chia nhóm Sáng tạo / Sản xuất audiobook / Hệ thống.
- Chỉ mục đang chọn có nền nổi bật.
- Xem trước đoạn: danh sách đoạn, nội dung đầy đủ, sao chép, nghe thử riêng từng đoạn.
- Nghe thử đoạn dùng VieNeu thực sự và lưu WAV tạm; cần model/giọng hợp lệ.
- Giữ nguyên các tính năng và dữ liệu dự án hiện có.

Cài đặt: tìm pyproject.toml, `uv sync --python 3.11`, `uv run vnvoice`.

Lưu ý: chưa kiểm thử trực tiếp GUI trên Windows; nên sao lưu dữ liệu trước khi chạy.


---

## docs/archive/UPGRADE_4.5.md

# VNVoice Studio 4.5 — Video & Lồng tiếng (bản mã nguồn)

## Có gì mới

- Thêm **Video & Lồng tiếng** vào nhóm **Sản xuất** trên thanh điều hướng; giữ các chức năng của 4.4.
- Nạp video MP4/MKV/MOV và xem/phát bằng Qt Multimedia (codec phụ thuộc Windows).
- Nạp SRT, sửa từng dòng phụ đề, thời điểm bắt đầu/kết thúc, thêm/xóa dòng, xuất SRT.
- Đặt tọa độ X/Y cho từng phụ đề trên khung tham chiếu 1920×1080 bằng cách nhấp sơ đồ vị trí hoặc nhập số; xuất ASS giữ vị trí và màu/cỡ chữ.
- Xuất MP4 bằng FFmpeg: đốt phụ đề lên hình (libass), hoặc nhúng track phụ đề mềm; giữ âm thanh gốc, thay bằng WAV/MP3 thuyết minh hoặc trộn âm thanh gốc với thuyết minh.
- Xuất video chạy trong hàng đợi worker, có thể yêu cầu dừng bằng nút Dừng sau đoạn hiện tại (FFmpeg sẽ bị kết thúc khi nhận cờ dừng).
- Không yêu cầu API AI. Không xóa dự án hoặc thư viện giọng cũ.

## Cài đặt

```powershell
$project = Get-ChildItem "D:\tool\VNVoice_Studio_4.5" -Recurse -File -Filter pyproject.toml | Select-Object -First 1
Set-Location $project.DirectoryName
uv sync --python 3.11
ffmpeg -version
uv run vnvoice
```

FFmpeg phải được cài riêng và `ffmpeg.exe` nằm trong PATH. Cần bản FFmpeg có encoder `libx264` và bộ lọc `ass`/libass cho phụ đề đốt vào video. Kiểm tra `ffmpeg -filters | Select-String ass`.

## Quy trình làm phim lồng tiếng

1. Tạo giọng và file WAV bằng tab Tạo giọng hoặc Đạo diễn truyện. Nếu muốn nhiều nhân vật, xuất audio ghép từ Đạo diễn truyện trước.
2. Trong Sách & Tài liệu → Phụ đề, xuất SRT từ lời thoại và thời lượng các đoạn âm thanh; hoặc nạp SRT có sẵn.
3. Mở **Video & Lồng tiếng**; chọn video, WAV/MP3 thuyết minh, SRT.
4. Chọn từng dòng để sửa thời gian, nội dung, vị trí; dùng sơ đồ X/Y để đặt phụ đề.
5. Chọn **Thay âm thanh**, **Trộn âm thanh**, hoặc **Giữ nguyên âm thanh gốc**. Chọn **Ghi phụ đề trực tiếp** để giữ vị trí và kiểu chữ.
6. Xuất MP4. File ASS được tạo cùng file video để có thể chỉnh sửa lại.

## Giới hạn hiện tại (quan trọng)

- Đây là trình ghép audio và phụ đề theo thời gian; **chưa có** tự nhận dạng giọng nói, tự dịch video, lip-sync khuôn miệng, tách lời khỏi nhạc nền, căn chỉnh âm thanh theo từng nhân vật/từng cảnh hay timeline đa track kiểu Premiere/DaVinci.
- Chế độ **Trộn** dùng `amix` 2 nguồn ở mức mặc định; chưa có ducking (tự giảm tiếng phim khi có thuyết minh), kiểm soát gain từng track hay đồng bộ độ trễ audio. Video gốc cần có track âm thanh để trộn.
- Phụ đề mềm MP4 (`mov_text`) **không giữ tọa độ ASS**. Muốn giữ vị trí phải chọn **Ghi phụ đề trực tiếp**.
- Sơ đồ vị trí phụ đề là **khung tham chiếu**, chưa vẽ trực tiếp lên khung video đang phát; vị trí chính xác sẽ được áp dụng khi xuất ASS/video.
- Qt Multimedia trên Windows có thể không hỗ trợ một số codec; FFmpeg vẫn có thể xử lý video đó nếu bản cài hỗ trợ.
- OCR, VieNeu inference và rendering PySide6 trên Windows chưa được kiểm thử trong môi trường xây dựng ZIP.

## Kiểm thử

- `PYTHONPATH=src python -m pytest -q`: **44 passed**.
- Đã thử FFmpeg với video mẫu tổng hợp 2 giây, âm thanh WAV và phụ đề ASS; file MP4 xuất ra có thời lượng 2 giây.
- Đã biên dịch cú pháp toàn bộ `src/vnvoice`.


---

## docs/archive/UPGRADE_4.6.md

# VNVoice Studio 4.6 — Video Dubbing Pro

Đây là bản nâng cấp dựa trên nguồn VNVoice Studio 4.5 do người dùng cung cấp.

## Đã triển khai
- Nhập phụ đề: `.srt`, `.ass`, `.ssa`, `.vtt`, `.lrc`.
- Xuất phụ đề: `.srt`, `.ass`, `.ssa`, `.vtt`, `.lrc` qua thư viện; giao diện chọn `.srt`, `.ass`, `.vtt`, `.lrc`.
- Thiết kế phụ đề ASS: font hệ thống, cỡ chữ, màu chữ (preset hoặc chọn tự do), màu viền, độ dày viền, bóng, màu tô karaoke.
- Karaoke ASS theo từ, **chia đều thời lượng câu**, không phải timestamp theo âm thanh thật.
- Giữ công cụ vị trí X/Y, sửa câu thoại, xem trước video và xuất video qua FFmpeg.
- Cảnh báo khi xuất sang định dạng không giữ được hiệu ứng.

## Giới hạn hiện tại
- Nhập ASS/SSA chỉ giữ nội dung, thời gian, vị trí `\pos` và dấu hiệu karaoke; không bảo toàn toàn bộ kiểu chữ/hiệu ứng gốc.
- LRC chỉ hỗ trợ thời gian theo dòng, không hỗ trợ timestamp từng từ.
- Chưa triển khai TTML, MicroDVD SUB, PGS/VobSub, WebVTT styling nâng cao.
- Chưa có timeline nhiều track kéo thả, live subtitle overlay trong video preview, hiệu ứng chữ ngoài ASS.
- Chưa tích hợp trích xuất hội thoại Whisper offline hay dịch phụ đề offline/online. Đây là phạm vi dự kiến cho 4.7.
- Chưa kiểm thử giao diện trên Windows/PySide6 trong môi trường xây dựng; đã kiểm tra cú pháp và các bài test Python.

## Chạy trên Windows 11
```powershell
cd "G:\VNVoice_Studio_4.6\VNVoice"
uv sync --python 3.11
uv run vnvoice
```
Cần cài FFmpeg và thêm vào PATH để xuất video. Nếu thư mục khác, chuyển đến nơi có `pyproject.toml`.

## Định hướng 4.7
1. Tách audio từ video qua FFmpeg; Silero VAD phát hiện đoạn có lời.
2. faster-whisper CPU INT8, lựa chọn model small/medium và tạo SRT có timestamp.
3. Nhận diện người nói tùy chọn; người dùng gán tên nhân vật thủ công.
4. Dịch offline Argos Translate hoặc mô hình local có hỗ trợ cặp ngôn ngữ; online qua adapter và khóa API riêng.
5. Checkpoint, hủy/tiếp tục, giới hạn bộ nhớ và xem trước bản dịch song ngữ.


---

## docs/archive/UPGRADE_4.7.md

# VNVoice Studio 4.7 — Video Subtitle Preview & Fullscreen

Nâng cấp trực tiếp từ mã nguồn 4.6. Giữ nguyên phần mềm tạo giọng và thư viện hiện có.

## Mới
- Nút **Toàn màn hình** mở cửa sổ phát video toàn màn hình. Nhấn ESC để đóng; phụ đề được hiển thị trong vùng chữ bên dưới hình.
- Khi phát, danh sách phụ đề tự chọn câu đang chạy và cập nhật vùng xem trước.
- Xem trước font trực quan bằng font cài trên Windows, màu và cỡ chữ được chọn; hiển thị nội dung câu đang chỉnh.
- Kiểm tra FFmpeg trước khi xuất; phụ đề ghi cứng sử dụng bộ lọc `ass` và mã hóa video H.264. Đã kiểm thử xuất MP4 có phụ đề bằng FFmpeg trên Linux.
- Vẫn hỗ trợ SRT/ASS/SSA/VTT/LRC và xuất ASS, SRT, VTT, LRC như 4.6.

## Giới hạn
- Preview font chỉ gần đúng: viền và bóng hiển thị trong bản render FFmpeg, không mô phỏng hoàn toàn trong QLabel.
- Toàn màn hình hiện hiển thị phụ đề ở panel bên dưới video, chưa overlay đúng tọa độ trực tiếp lên khung video; bản xuất MP4 ghi cứng sử dụng tọa độ ASS.
- Karaoke vẫn chia thời gian đều theo từ, chưa có word alignment.
- Chưa xác minh giao diện trên Windows/PySide6 thực tế; cần kiểm tra codec Qt Multimedia của máy.
- Khi muốn phụ đề chắc chắn hiển thị trong mọi trình phát, tích **Ghi phụ đề trực tiếp lên video** trước khi xuất. Khi bỏ chọn, video chứa track phụ đề mềm và trình phát có thể mặc định ẩn track.

## Chạy
```powershell
cd 'G:\VNVoice_Studio_4.7\VNVoice'
uv sync --python 3.11
uv run vnvoice
```

Cần cài FFmpeg có `ass`/`libass` và `libx264`, kiểm tra bằng `ffmpeg -filters` và `ffmpeg -encoders`.


---

## docs/archive/UPGRADE_4.8.md

# VNVoice Studio 4.8 — Live Subtitle Overlay

Nâng cấp trực tiếp từ mã nguồn 4.7.

- Bỏ ô **Xem trước font** riêng và ô phụ đề nền xanh nằm dưới video.
- Bỏ sơ đồ vị trí phụ đề tách biệt; phụ đề nằm trực tiếp trên khung video nhỏ, nền trong suốt.
- Khung hình dùng QGraphicsVideoItem và QGraphicsTextItem trong cùng QGraphicsScene; font, màu, cỡ chữ và vị trí thay đổi trực tiếp trên khung hình.
- Kéo phụ đề bằng chuột trên video để thay đổi vị trí, đồng bộ X/Y vào dòng phụ đề đang chọn.
- Biểu tượng ⛶ nhỏ ở góc trên bên phải mở toàn màn hình; ESC đóng toàn màn hình.
- Toàn màn hình dùng chính khung video hiện tại, không tách phụ đề ra một panel khác.
- Khi phát/tua video, phụ đề được đồng bộ theo thời gian; hết thời gian câu thì tự ẩn.
- Xuất video giữ logic FFmpeg ASS burn-in của 4.7; cần FFmpeg với libass và libx264.

## Giới hạn cần biết
- Viền và bóng chữ trong preview chưa giống 100% với libass; xuất video dùng ASS.
- Chưa có hiệu ứng karaoke tô chữ chạy theo thời gian trên khung xem trước (xuất ASS vẫn hỗ trợ).
- Tọa độ preview dùng hệ tham chiếu 1920x1080, video được fit theo tỷ lệ khung.
- Chưa kiểm thử Qt Multimedia trực tiếp trên Windows; nếu video đen, cần kiểm tra backend multimedia và codec.

## Cài đặt
```powershell
cd "G:\\VNVoice_Studio_4.8\\VNVoice"
uv sync --python 3.11
uv run vnvoice
```


---

## docs/archive/UPGRADE_4.9.md

# VNVoice Studio 4.9 – Video Studio Pro

## Implemented
- New video editor workflow labels and integrated offline transcription / translation controls.
- Hover-only floating video controls, with play/pause and fullscreen icons directly inside the video canvas. Controls hide after 2.2 seconds of inactivity or when pointer leaves the canvas.
- Live karaoke word highlighting in transparent on-video subtitles, using equal duration per word (not true word-level alignment).
- Offline transcription: `faster-whisper` optional, CPU/int8, model `small`, Silero VAD through faster-whisper, extracted mono 16 kHz audio using FFmpeg. First run can download weights.
- Offline subtitle translation: Argos Translate optional. **Language model packages must be installed separately**. Source language must be specified explicitly for translation.
- Online translation: LibreTranslate-compatible HTTPS `/translate` endpoint configured by user. Subtitle text is transmitted to that endpoint. No online service is contacted by default.
- Translation preserves subtitle timecodes, X/Y coordinates, and ordering. Users are prompted before replacing existing subtitles.

## Installation
```powershell
cd 'G:\VNVoice_Studio_4.9\VNVoice'
uv sync --python 3.11
uv run vnvoice
```
Optional offline ASR/translation dependencies:
```powershell
uv sync --python 3.11 --extra subtitle_offline
```
FFmpeg must be available in PATH. Models for ASR and translation are separate from VNVoice TTS voice models.

## Limitations
- Karaoke live preview uses equal timing per word; it is not forced alignment with audio.
- No lip-sync, soundtrack separation, or automatic speaker diarization in this release.
- Argos language packs need separate installation, and translation availability depends on the installed pair.
- Online mode requires a working LibreTranslate-compatible HTTPS endpoint, which may need API credentials unsupported by this simple UI.
- Qt GUI playback and model inference have not been verified on the user's Windows machine; unit tests exercise non-GUI logic only.
- FFmpeg burn-in still requires the 'Ghi phụ đề trực tiếp lên video' checkbox and FFmpeg libass support.


---

## docs/archive/UPGRADE_5.0.md

# VNVoice Studio 5.0 – Compact Video Workspace

Nâng cấp từ mã nguồn VNVoice Studio 4.9.

- Tách **Nhận dạng & Dịch sub** thành tab độc lập ở thanh điều hướng, chia sẻ video và danh sách phụ đề với tab Video & Lồng tiếng.
- Tab Video chỉ giữ biên tập, preview, chỉnh phụ đề, tạo kiểu và xuất.
- Thu gọn phần chọn file nguồn để dành diện tích cho trình biên tập.
- Preview có tỷ lệ chiều cao theo chiều rộng, dựa trên tỷ lệ khung hình video; không kéo dài vùng đen vô ích khi thay đổi chiều rộng.
- Có thể kéo vạch phân chia giữa danh sách phụ đề và preview để điều chỉnh diện tích.
- Nút Play và Fullscreen dạng icon nhỏ, vẫn giữ các điều khiển nổi tự ẩn khi rê chuột lên preview.
- Giữ nguyên karaoke trực quan, ASS, FFmpeg export, Whisper offline và Argos/LibreTranslate từ 4.9.

## Chạy

```powershell
cd "G:\\VNVoice_Studio_5.0\\VNVoice"
uv sync --python 3.11
uv run vnvoice
```

## Kiểm tra

`PYTHONPATH=src python -m pytest -q tests`: 54 passed trên môi trường kiểm thử Linux. Chưa xác minh GUI/Qt Multimedia trên Windows 11.

## Giới hạn

Preview hiển thị đúng tỷ lệ trong vùng điều khiển khi video có kích thước native hợp lệ; một số nguồn video có tỷ lệ pixel không vuông có thể cần hiệu chỉnh thêm. Karaoke vẫn chia đều thời lượng theo từ; chưa có forced alignment chính xác. Nhận dạng và dịch vẫn cần cài mô hình/gói phụ thuộc tương ứng.


---

## docs/archive/UPGRADE_5.1.md

# VNVoice Studio 5.1 – Smart Video Workspace

## Fixes
- Fullscreen preview: switch graphics view to expanding policy; refit scene after fullscreen layout settles; restore embedded sizing on exit.
- New video: clear subtitle table, editing fields, subtitle path, preview caption, seek slider and clock; confirm before discarding existing cues.
- Stale recognition results: results from a previous video cannot overwrite the currently loaded video's subtitle table.
- Offline ASR: selectable Whisper model and beam size, VAD, word timestamps, overlap cleanup and simple near-duplicate suppression.

## Installation
`uv sync --python 3.11` then `uv run vnvoice`.
Optional recognition: `uv sync --python 3.11 --extra subtitle_offline`.
FFmpeg must be available on PATH.

## Notes
- Model accuracy is content-dependent; music and overlapping voices still need manual review.
- The first Whisper run can download weights.
- Automated tests are not a substitute for a Windows Qt Multimedia GUI test.
- The scene uses KeepAspectRatio; letterboxing may remain when video and monitor aspect ratios differ, to avoid cropping the picture.


---

## docs/archive/UPGRADE_5.2.md

# VNVoice Studio 5.2 – Translation Diagnostics & Preview Controls

## Thay đổi
- Nút Preview nổi bo tròn, nền trong suốt, hover nhẹ, tự ẩn sau 1,8 giây.
- Thêm kiểm tra tình trạng dịch offline: gói ngôn ngữ và đường dịch Argos.
- Nút tải/cài mô hình Argos theo cặp ngôn ngữ được chọn, yêu cầu xác nhận trước khi tải.
- Thêm ô API key (ẩn nội dung) cho LibreTranslate HTTPS và nút kiểm tra kết nối.
- Báo lỗi kết nối HTTP, URL hoặc định dạng phản hồi rõ hơn.
- Chặn kết quả dịch tác vụ cũ ghi đè phụ đề đã sửa hoặc video mới.

## Giới hạn
- Đây là bản sửa lỗi kết nối và chuẩn bị dịch, KHÔNG phải mô hình dịch điện ảnh theo ngữ cảnh. Argos vẫn dịch từng dòng.
- Máy chủ online cần URL endpoint `/translate` tương thích LibreTranslate, không phải URL trang chủ.
- Không tự tải mô hình nếu người dùng chưa bấm nút và xác nhận.
- Chưa kiểm thử GUI thực tế trên Windows hoặc hiệu năng mô hình tại máy người dùng.


---

## docs/archive/UPGRADE_5.3.md

# VNVoice Studio 5.3 – Gemini Subtitle Translation + Preview Aspect Fix

- Preview scene now uses the video source aspect ratio, removing the extra internal black letterboxing caused by a fixed 1920×1080 scene. The outside area may still have black bars when the player panel and source video have different ratios. Subtitle Y coordinates continue to be stored in 1920×1080 reference units and are mapped into the preview scene.
- Tab **Nhận dạng & Dịch sub** adds Gemini translation, model selection, API key, translation style presets (film, lyrics, historical, documentary, custom), and custom prompt.
- Gemini translates batches with nearby dialogue context, preserving cue count, timing, order, and X/Y. A malformed response is rejected instead of corrupting subtitles. Online requests require user action and transmit subtitle text to Google. No Gemini key is saved in project settings.
- Test Gemini connection before translating. Model names and available quotas depend on your Google account.
- Argos/LibreTranslate remain as legacy options. Gemini is an alternative when offline language packs are unavailable.
- Note: model quality, key validity, network and actual Windows Qt playback require user-side testing. The preview is a Qt Multimedia video surface, so source aspect/metadata issues may still require further adjustments.

## Windows installation

```powershell
cd 'G:\VNVoice_Studio_5.3\VNVoice'
uv sync --python 3.11
uv run vnvoice
```

For Whisper transcription: `uv sync --python 3.11 --extra subtitle_offline`.

## Gemini setup

1. Obtain a Gemini API key from https://aistudio.google.com/apikey
2. Open **Nhận dạng & Dịch sub** > **Gemini · Dịch theo ngữ cảnh**.
3. Select a model, enter the key, choose target language and style/prompt, then **Kiểm tra engine**.
4. Export a backup SRT before clicking **Dịch phụ đề**.


---

## docs/archive/UPGRADE_5.4.md

# VNVoice Studio 5.4 — Preview Player & Subtitle Dubbing

## Thay đổi
- Preview có thanh điều khiển nổi **trong video**, với thanh tiến trình, Play/Pause, âm lượng, CC và Fullscreen. Điều khiển là QWidget gắn viewport, không bị thu nhỏ theo tọa độ scene; tự ẩn khi rời chuột.
- Loại bỏ các nút Play/Fullscreen ngoài khung video; tái sử dụng cùng thanh điều khiển khi toàn màn hình.
- Tab Nhận dạng & Dịch sub chỉ còn **Gemini** cho dịch phụ đề; giữ Whisper offline cho nhận dạng giọng nói. Gỡ các điều khiển Argos/LibreTranslate và phụ thuộc Argos khỏi extra subtitle_offline.
- Thêm **Tạo lồng tiếng từ phụ đề** trong tab Video. Hỗ trợ nội dung SRT/ASS/SSA/VTT/LRC đã nhập; chọn giọng VieNeu, tốc độ và tạo WAV theo thời gian bắt đầu/kết thúc từng câu.
- Kết quả lồng tiếng tự điền vào ô Thuyết minh, có thể trộn với tiếng gốc hoặc thay tiếng gốc rồi xuất MP4.

## Giới hạn
- Việc tạo giọng theo từng câu có thể tốn thời gian trên CPU. Nếu một câu quá dài so với khoảng timecode, âm thanh sẽ bị cắt để tránh đè lên câu sau; chưa có auto-fit theo độ dài từng câu hay tách người nói.
- Gemini cần API key hợp lệ và kết nối Internet; không gửi nội dung khi người dùng chưa bấm dịch.
- Chưa kiểm thử thực tế GUI PySide6 và engine VieNeu trên Windows 11; 64 bài kiểm thử Python đã đạt trên môi trường phát triển.

## Chạy
```powershell
cd "G:\VNVoice_Studio_5.4\VNVoice"
uv sync --python 3.11
uv run vnvoice
```
Để nhận dạng hội thoại Whisper: `uv sync --python 3.11 --extra subtitle_offline`.
Để xuất video và tạo lồng tiếng: cài FFmpeg có trong PATH.


---

## docs/archive/UPGRADE_5.7.md

# VNVoice Studio 5.7 – Cinematic / Creative Studio

Bản nâng cấp trực tiếp từ mã nguồn 5.4 do người dùng cung cấp.

## Đã triển khai
- Cài đặt > Giao diện: Cinematic Dark, Minimal Light, **Creative Studio (tím than)**; chọn và xem thử trực tiếp, lưu vào settings.json, khôi phục khi mở lại.
- Sidebar gọn hơn (232 px), khoảng cách mục và trạng thái mục được chọn được cải thiện.
- Bỏ mô tả dài ở đầu Preview và dòng chú thích thừa dưới bảng phụ đề.
- Thanh seek của video dùng trực tiếp mili-giây của QMediaPlayer (positionChanged / durationChanged), tránh lượng tử hóa qua thang 0..1000.
- Bổ sung nút **Kiểm tra sub** để cảnh báo phụ đề chồng thời gian, trống, quá dài và quá nhanh, không sửa nội dung gốc.
- Giữ tính năng Gemini, Whisper, lồng tiếng từ phụ đề, karaoke và FFmpeg từ 5.4.

## Chưa triển khai trong bản này
- Timeline đa track, waveform, ducking, đồng bộ giọng theo từng từ, và thay đổi kiến trúc Preview hoàn toàn.
- Chưa có kiểm thử trực tiếp Qt Multimedia/ONNX/Gemini trên Windows.
- Kiểm thử tự động là unit test Python, không đảm bảo render video thành công trên mọi máy.

## Cài đặt
Giải nén ZIP vào G:\\VNVoice_Studio_5.7, sau đó:

```powershell
cd 'G:\VNVoice_Studio_5.7\VNVoice'
uv sync --python 3.11
uv run vnvoice
```

Muốn nhận dạng bằng Whisper offline: `uv sync --python 3.11 --extra subtitle_offline`.
Cần FFmpeg có trong PATH để xuất video.


---

## docs/archive/UPGRADE_5.8.md

# VNVoice Studio 5.8 — Audio Mix & Subtitle Export Fix

- Export MP4: explicitly disables source subtitle streams when burning captions, avoiding an embedded subtitle track appearing on top of the new burned captions in players.
- New original-audio and dubbing-audio volume controls (0–200%) in **Video & Lồng tiếng → Thiết kế chữ, karaoke và xuất video**.
- Mixed audio now uses independent volume filters and `amix normalize=0`, preventing unintended automatic attenuation.
- Preview floating controls: reduced height, lighter translucent background and consistent icon sizing; seek remains wired to `QMediaPlayer.positionChanged`.

## Important limitations

- If the *pixels of the original video already contain subtitles* (hardcoded/burned-in), FFmpeg cannot simply remove those pixels. A second burned subtitle can still overlap. Use a clean source video, move the new subtitles, or disable burning and use a soft subtitle track.
- Existing subtitle tracks in a source container are omitted when burning new subtitles; this does not erase hardcoded captions.
- If a source has no audio track, mixing narration with original audio requires a separate fallback and is not covered by this release.
- Preview UI and FFmpeg render have not been tested on Windows; Python tests exercise command generation and validation only.


---

## docs/archive/UPGRADE_5.9.md

# VNVoice Studio 5.9 – Minimal Preview & Speaker Diarization

## Đã thay đổi
- Preview: bỏ lớp thanh điều khiển nền tối phủ lên video; thanh Play, tua, âm lượng, CC, toàn màn hình nằm dưới video và không che phụ đề. Loại bỏ tiêu đề PREVIEW thừa. Giữ phụ đề trên hình.
- Fullscreen: di chuyển cả video và thanh điều khiển vào cửa sổ toàn màn hình rồi khôi phục bố cục khi thoát.
- Danh sách phụ đề: bổ sung cột **Nhân vật**, có thể sửa trực tiếp nhãn Speaker.
- Tab Nhận dạng & Dịch sub: thêm **Phân vai giọng nói (pyannote)** và lựa chọn số người nói. Chạy trên CPU, mô hình tùy chọn.
- Kết quả phân vai được ghép vào câu phụ đề theo thời gian chồng lấn lớn nhất; giữ nguyên văn bản và timecode.
- Dịch chỉ bằng Gemini; giữ chức năng lồng tiếng và mixer của 5.8.

## Cài đặt
```powershell
uv sync --python 3.11
uv run vnvoice
```
Nhận dạng lời nói: `uv sync --python 3.11 --extra subtitle_offline`
Phân vai người nói: `uv sync --python 3.11 --extra speaker_diarization`

Trước khi tải mô hình pyannote Community-1, người dùng cần chấp nhận điều kiện truy cập tại https://huggingface.co/pyannote/speaker-diarization-community-1 và cung cấp Hugging Face token khi cần. Mô hình tải lần đầu qua Internet; suy luận sau đó thực hiện cục bộ. Cần FFmpeg trong PATH.

## Giới hạn quan trọng
- Speaker diarization chỉ phân biệt *giọng nói*, không tự xác định tên nhân vật hay khuôn mặt.
- Cột Nhân vật là nhãn biên tập, chưa tự động gán nhiều giọng VieNeu hay xuất metadata speaker vào SRT/ASS. Không tự lưu bản đồ nhân vật giữa các dự án.
- Phân vai có thể sai khi nhiều người nói chồng nhau, nhạc nền, giọng giả hoặc video có thuyết minh.
- Không kiểm thử GUI thực tế trên Windows 11, FFmpeg hay tải mô hình pyannote trong môi trường này.
- Các khoảng đen do video có tỷ lệ khác cửa sổ được giữ lại để không bóp méo hoặc cắt hình.


---

## docs/archive/UPGRADE_6.0.md

# VNVoice Studio 6.0 — Video Voice Sync & Character Mapping

Nâng cấp trực tiếp từ mã nguồn 5.9.

## Đã sửa
- `refresh_voices()` đồng bộ thêm combo chọn giọng trong tab Video; có nút quét lại thư viện.
- Trong Video, phần **Phân vai & Giọng** có bảng gán giọng VieNeu cho từng nhãn Speaker/nhân vật. Bảng được làm mới sau khi phân vai hoặc sửa cột Nhân vật.
- Lồng tiếng từng câu chọn giọng theo Speaker; nếu không gán giọng riêng thì dùng giọng chung.
- Vị trí phụ đề: chọn **Dòng hiện tại**, **Các dòng đã chọn**, hoặc **Toàn bộ phụ đề**; chọn nhiều dòng bằng Ctrl/Shift trong bảng.
- Khi mở video mới, dữ liệu phân vai/giọng của phiên video trước được xóa.
- Khi dịch Gemini, giữ lại nhãn Speaker theo thứ tự dòng khi số lượng câu không đổi.

## Giới hạn cần lưu ý
- Chưa có kiểm thử GUI thực tế trên Windows. Đã kiểm tra cú pháp và unit test.
- Giọng phân vai lưu trong phiên làm việc, chưa lưu vào file dự án riêng để mở lại.
- SRT/VTT không lưu nhãn Speaker tiêu chuẩn; khi xuất các định dạng này rồi nhập lại, có thể mất phân vai.
- Nếu âm thanh câu lồng tiếng vượt khung timecode, pipeline hiện tại có thể cắt đuôi câu. Cần nâng cấp time-stretch và cảnh báo.
- Thư viện giọng cần có các profile hợp lệ trong hệ thống lưu trữ VNVoice.

## Chạy trên Windows
```powershell
cd "G:\VNVoice_Studio_6.0\VNVoice"
uv sync --python 3.11
uv run vnvoice
```


---

## docs/archive/UPGRADE_6.1.md

# VNVoice Studio 6.1 – Subtitle Timing & Dubbing Integrity

## Fixed

- Lồng tiếng theo phụ đề không còn cắt đuôi câu khi TTS dài hơn timecode SRT/ASS.
- Tạo file WAV dựa trên độ dài thực tế của từng câu; các câu chồng nhau được trộn thay vì xóa âm cuối.
- Thêm phụ đề tại vị trí hiện tại: tự sắp xếp theo thời gian bắt đầu, không còn nằm cuối bảng.
- Khi sửa thời gian bắt đầu/kết thúc, bảng tự sắp xếp lại và vẫn chọn dòng vừa sửa.
- Giữ cột Speaker và vị trí X/Y khi sắp xếp.

## Lưu ý quan trọng

- Giữ đủ chữ **không đồng nghĩa** với khớp thời lượng video: nếu lời thoại dài hơn khoảng phụ đề, có thể chồng âm câu tiếp theo hoặc kéo dài quá cuối video. Cần điều chỉnh tốc độ đọc, sửa timecode hoặc phân chia câu; phiên bản này không tự rút ngắn nội dung.
- Khi xuất MP4, nếu track WAV dài hơn video, phần sau cuối video có thể không phát tùy chế độ ghép FFmpeg.
- Các đoạn nói chồng nhau được trộn; chưa có thuật toán tự động phân bổ khoảng trống hay time-stretch thích ứng.
- Chưa kiểm thử giao diện trên Windows 11; đã có kiểm thử hồi quy bằng audio thực tế với FFmpeg.

## Cài đặt

```powershell
cd "G:\\VNVoice_Studio_6.1\\VNVoice"
uv sync --python 3.11
uv run vnvoice
```


---

## docs/archive/UPGRADE_6.2.md

# VNVoice Studio 6.2 – Subtitle Export Inspector & Gemini Recovery

## Changes
- New checkbox **Video nguồn đã có phụ đề cứng** in Video & Lồng tiếng. This is a user-supplied flag: FFprobe cannot reliably identify text burned into video pixels.
- Before burning subtitles into video, warn about hard subtitles, overlapping cue times, exact duplicate cues, invalid times, and blank captions. The user can cancel export and correct the source. This does not remove pre-existing hardcoded text.
- Existing FFmpeg behavior excludes original subtitle streams when burning a new ASS layer (`-sn`); when soft muxing, only the selected ASS stream is mapped.
- Gemini translation now asks for a JSON schema and retries malformed or misaligned responses using progressively smaller batches, preserving cue timestamps and order. It does not retry quota/auth/network failures or silently accept invalid results.

## Limitations
- No automated hard-subtitle detection or removal, OCR, visual inpainting, or new timeline editor.
- The Gemini API requires a valid key, quota and a model that accepts structured JSON output; no live API verification was performed.
- Qt GUI was not exercised on Windows; automated Python tests validate the underlying logic.

## Windows setup
```powershell
cd 'G:\VNVoice_Studio_6.2\VNVoice'
uv sync --python 3.11
uv run vnvoice
```

## Notes
For video with permanently burned Chinese captions, choose a clean source, export a selectable soft subtitle track, or manually reposition new captions. Do not expect `-sn` to erase pixels.


---

## docs/archive/UPGRADE_6.3.md

# VNVoice Studio 6.3 — Windows CPU Stability

- Bổ sung nút **Kiểm tra môi trường nhận dạng / FFmpeg** ở tab Nhận dạng & Dịch sub.
- Thông báo rõ thiếu FFmpeg thay vì `WinError 2`; hỗ trợ PATH, `VNVOICE_FFMPEG_BIN`, `FFMPEG_BIN`, thư mục `tools/ffmpeg/bin`, `ffmpeg/bin` trong dự án và `D:/tool/ffmpeg/bin`.
- Đồng bộ cách gọi FFmpeg giữa nhận dạng, phân vai, ghép audio và xuất video.
- Whisper mặc định `small`, beam search 3 cho CPU.
- Tách VieNeu thành extra `tts_vieneu`: môi trường Windows x64 vẫn có thể cài giao diện, xử lý phụ đề và Whisper khi gói `kaldi-native-fbank` chưa hỗ trợ nền tảng. TTS VieNeu **không chạy** nếu chưa cài extra tương thích; không bỏ qua dependency bằng `--no-deps`.
- Bỏ `uv.lock` cũ để tránh mang theo các phiên bản đã giải quyết không tương thích; chạy `uv lock` hoặc `uv sync` trên máy đích.

## Windows PowerShell

```powershell
cd 'D:\tool\VNVoice'
uv sync --python 3.11 --extra subtitle_offline
uv run --no-sync vnvoice
```

Để bật phân vai, thử `uv sync --python 3.11 --extra subtitle_offline --extra speaker_diarization` (có thể tải thêm nhiều thư viện/mô hình và yêu cầu Hugging Face token). TTS VieNeu chưa được xác nhận cài thành công trên Windows x64, vì vậy chưa bật mặc định.

## Giới hạn

Chưa tích hợp tự tải FFmpeg, không tự động nhận diện phụ đề cứng trong hình, chưa tối ưu mô hình Whisper bằng benchmark thực tế trên Windows.


---

## docs/archive/UPGRADE_6.4.md

# VNVoice Studio 6.4 Pro – Neon UI Upgrade

## Đã thực hiện
- Cập nhật nhận diện ứng dụng, tiêu đề, kích thước cửa sổ.
- Thanh quy trình 5 bước ở đầu giao diện; các nút chuyển tới trang chức năng tương ứng.
- Điều hướng nhóm mới: Tổng quan, Sáng tạo giọng, Video & Phụ đề, Sản xuất nội dung, Hệ thống.
- Trang Tổng quan mới với nút điều hướng hoạt động.
- Bộ stylesheet neon xanh/tím cho giao diện tối: viền, nhóm, tab, nút, thanh tiến độ, vùng nhập.
- Giữ nguyên backend nhận dạng Whisper, dịch Gemini, lồng tiếng, xuất video, và cấu hình VieNeu tùy chọn của 6.3.
- Sửa mapping chỉ số trang để điều hướng đúng sau khi đổi thứ tự menu.

## Giới hạn
- Đây là nâng cấp giao diện thực tế trên PySide6, không phải bản sao pixel-perfect ảnh mẫu.
- Nút quy trình 01/03/04/05 điều hướng đến trang Video & Lồng tiếng hiện hữu; không tự thay đổi tab con.
- Chưa chạy smoke-test giao diện Windows; môi trường build thiếu PySide6.
- Không khẳng định đã sửa GPU NVENC hay tương thích TTS VieNeu trên Windows x64.

## Chạy trên Windows
```powershell
cd 'D:\tool\VNVoice_6.4\VNVoice'
uv sync --python 3.11 --extra subtitle_offline
uv run --no-sync vnvoice
```

## Kiểm tra
`PYTHONPATH=src python -m pytest -q`: 82 passed (Linux, unit tests).
`python -m compileall -q src/vnvoice`: passed.


---

## docs/archive/UPGRADE_6.5.md

# VNVoice Studio 6.5 – Clean Workspace

Nâng cấp từ mã nguồn 6.4, tập trung làm gọn giao diện PySide6 mà không thay đổi pipeline nhận dạng, dịch, lồng tiếng hay xuất video.

## Đã thực hiện
- Bỏ thanh quy trình 5 nút trùng chức năng với sidebar, trả lại chiều cao cho workspace.
- Thay dashboard gồm nhiều thẻ lớn bằng màn hình tối giản: mở Video & Lồng tiếng, Nhận dạng & Dịch, Tạo giọng, Thư viện.
- Bỏ dòng gợi ý phần cứng cố định ở Tổng quan; giữ thông tin môi trường trong màn hình kiểm tra chuyên biệt.
- Thu gọn sidebar (218 px), chiều cao mục điều hướng và khoảng đệm cửa sổ.
- Giảm chiều cao header, dùng viền nhấn màu xanh và sidebar chọn màu tím thay vì viền neon dày trên mọi vùng.
- Ghi nhớ trang làm việc cuối cùng và kích thước/vị trí cửa sổ bằng QSettings khi đóng; phục hồi khi khởi động.
- Giữ các tab và xử lý chức năng cũ, không thay đổi cơ chế CPU/libx264.

## Chạy trên Windows 11
```powershell
cd 'D:\tool\VNVoice_6.5\VNVoice'
uv sync --python 3.11 --extra subtitle_offline
uv run --no-sync vnvoice
```

Tùy chọn `tts_vieneu` vẫn không cài mặc định do phụ thuộc kaldi-native-fbank chưa tương thích Windows x64. Không dùng `--extra tts_vieneu` trừ khi đã xác minh môi trường.

## Kiểm tra
Chạy `PYTHONPATH=src pytest -q` trong môi trường có pytest. Kiểm thử tự động không thay thế việc kiểm tra hiển thị thực tế trên Windows.

## Chưa triển khai
- Timeline kéo thả, tự lưu dự án định kỳ, Smart Dubbing Timing và batch processing: đây là hạng mục tính năng lớn, cần thiết kế/kiểm thử riêng.
- Giao diện chưa phải bản sao pixel-perfect của hình concept.


---

## docs/archive/UPGRADE_6.6.md

# VNVoice Studio 6.6 — Focused Studio & Contrast Pass

## Thay đổi có trong mã nguồn

- Xóa hoàn toàn mục điều hướng **Tổng quan** và trang **Không gian làm việc**. Khởi động mặc định vào **Video & Lồng tiếng** khi không có trang hợp lệ được lưu; cấu hình cũ trỏ tới trang 8 được chuyển sang trang 5.
- Giữ các nhóm Sáng tạo giọng, Video & Phụ đề, Sản xuất nội dung, Hệ thống; giữ trang tính năng cũ và ánh xạ điều hướng.
- Bổ sung quy tắc tương phản và focus cho ô nhập, hộp chọn, bảng, trạng thái vô hiệu hóa, tooltip, combobox và spinbox. Có phân biệt dark/light theme.
- Thêm `install_windows.ps1` cài phụ thuộc theo nhóm và kiểm tra FFmpeg/FFprobe.
- Kiểm thử tĩnh cho điều hướng, các cặp màu chính và ranh giới phụ thuộc.

## Kiểm tra logic / quy trình (mức mã nguồn)

1. Video & Lồng tiếng: nạp nguồn video/phụ đề, xem trước, chỉnh sửa, tạo giọng và xuất.
2. Nhận dạng & Dịch sub: Whisper offline; phân vai pyannote (tùy chọn); Gemini trực tuyến (cần API key).
3. Tạo giọng / Clone & Thư viện: yêu cầu engine VieNeu. Phần cài mặc định trên Windows x64 chưa kích hoạt được VieNeu do phụ thuộc kaldi-native-fbank.
4. Sách & Tài liệu / Đạo diễn truyện / Studio âm thanh: giữ mã nguồn và luồng cũ, không tái cấu trúc engine.
5. Xuất video: trên cấu hình NVIDIA 940MX driver 462.31, NVENC FFmpeg mới không tương thích; nên chọn libx264 CPU.

## Cài đặt Windows PowerShell

```powershell
cd "D:\tool\VNVoice_6.6\VNVoice"
.\install_windows.ps1
uv run --no-sync vnvoice
```

Nhóm tính năng mở rộng:

```powershell
.\install_windows.ps1 -WithDiarization -WithOCR -WithBuild -WithTests
```

Hoặc cài trực tiếp:

```powershell
uv sync --python 3.11 --extra subtitle_offline --extra speaker_diarization --extra ocr --extra build --extra test
```

`pyproject.toml` là nguồn khai báo đầy đủ; không chạy `pip install -r requirements.txt` chồng lên môi trường `uv` khi không cần thiết.

**Ngoại lệ:** `tts_vieneu` chưa thể cài trên Windows x64 bằng cấu hình hiện tại do `kaldi-native-fbank` thiếu wheel. OCR cần chương trình Tesseract/Poppler; FFmpeg/FFprobe phải có trên PATH. Pyannote có thể yêu cầu tải model và xác thực Hugging Face. Gemini cần Internet/API key.

## Giới hạn xác minh

Đã kiểm tra cú pháp Python và các bài test pytest trong môi trường Linux; chưa chạy giao diện PySide6 và pipeline thực tế trên Windows. Kiểm tra tương phản tập trung các cặp màu chủ đạo và các selector dùng chung, không phải chứng nhận toàn bộ pixel trên mọi theme / trạng thái / màn hình.


---

## docs/archive/UPGRADE_8.0_STATUS.md

# VNVoice Studio 8.0 – Engineering Preview

## Đã triển khai trong gói này
- Cập nhật nhận diện ứng dụng 8.0.
- Sidebar co giãn, thu gọn/mở rộng bằng Ctrl+B, tooltip tên trang, lưu trạng thái và vị trí splitter.
- Giảm minimum window xuống 760×540; các trang hiện tại tiếp tục cuộn độc lập.
- Thêm `job_manager.py`: SQLite WAL, trạng thái tác vụ có kiểm soát, checkpoint, retry, recovery và kiểm thử.
- Giữ các chức năng 6.6 hiện có, không tự ý thay engine hoặc xóa dữ liệu.

## Chưa hoàn thành / chưa xác nhận
- JobStore mới là lớp lưu trạng thái độc lập, **chưa được nối vào mọi worker hiện hữu**.
- Chưa viết lại toàn bộ các workspace theo thiết kế 7 module; hiện vẫn giữ trang 6.6.
- Chưa có timeline video multi-track hoàn chỉnh, Quality Inspector, Model Manager và AI Orchestrator mới.
- Chưa kiểm thử GUI thực tế trên Windows, chưa benchmark VieNeu/Whisper, chưa có installer mới.
- Một số dependency cũ của VieNeu/pyannote/FFmpeg có thể cần cài bổ sung.

## Cài và chạy
Trong PowerShell ở thư mục `VNVoice`:

```powershell
uv sync
uv run vnvoice
```

Chạy kiểm thử:

```powershell
uv sync --extra test
uv run pytest -q
```

Đây là **bản engineering preview**, không phải bản phát hành 8.0 hoàn thiện mọi giai đoạn.


---

## docs/archive/UPGRADE_8.2_AUDIO_UI.md

# VNVoice Studio 8.2 – sửa Preview và lồng tiếng

## Đã thay đổi
- Thay ký tự điều khiển Preview bằng biểu tượng chuẩn của Qt (play/pause, âm lượng, fullscreen); cập nhật icon theo trạng thái.
- Giảm khoảng cách trong thanh Preview, bỏ hướng dẫn dài ở đầu Video Studio (chuyển thành tooltip), rút ngắn nhãn danh sách phụ đề, giảm chiều cao tối thiểu bảng, bỏ stretch trống ở cuối panel, chia lại tỷ lệ panel.
- Lồng tiếng SRT: giữ đủ câu, nhưng nếu audio câu trước dài hơn mốc bắt đầu câu sau thì **dời câu sau tới khi câu trước kết thúc**, không cộng chồng hai tín hiệu. Loại các cue trùng khớp tuyệt đối (timecode, text, speaker).

## Giới hạn quan trọng
- Khi nhiều câu dài hơn thời gian phụ đề, audio sẽ lệch so với hình. Không tự cắt lời hoặc ép tăng tốc. Cần sửa phụ đề, rút gọn câu dịch hoặc chỉnh tốc độ phù hợp trước khi xuất video.
- Nếu người dùng chọn Trộn âm thanh gốc và video đã có lời nói, tiếng gốc và tiếng thuyết minh vẫn có thể phát đồng thời. Chọn Thay âm thanh gốc để loại bỏ giọng nguồn.
- Nếu các câu lặp nội dung nhưng timecode khác nhau, hệ thống không tự xóa vì có thể là thoại lặp hợp lệ.

## Kiểm thử
- Python compileall thành công.
- 92/93 bài kiểm thử chạy thành công; 1 bài kiểm thử navigation cũ yêu cầu chuỗi mã nguồn 6.6 không còn đúng trong 8.1 (không liên quan thay đổi 8.2).
- Chưa kiểm thử giao diện trực tiếp trên Windows 11 hoặc render từ mẫu người dùng do thiếu môi trường engine.


---

## docs/archive/UPGRADE_8.3_DURATION_FIX.md

# VNVoice Studio 8.3 — WAV duration fix

Fix: `subtitle_dubbing.py` no longer writes the entire over-allocated memmap. Output ends at the final scheduled TTS sample plus 250 ms. Long utterances are not cut to subtitle timecodes. Regression tests cover both the silent-tail issue and preservation of long lines.

This is a targeted fix, not a completed implementation of all previously proposed UI, task-engine, and video features.


---

## docs/archive/UPGRADE_8.4.md

# VNVoice Studio 8.4 — Video Sync & Preview

- Track lồng tiếng có thời lượng khóa theo video gốc (ffprobe), hoặc theo kết thúc phụ đề nếu chưa có video.
- Mỗi câu được căn trong khoảng timecode của nó, không đẩy các câu sau và không kéo dài track.
- Khi lời thoại quá dài, báo rõ câu nào cần chỉnh; không tự cắt nội dung.
- Có điều chỉnh giới hạn tăng tốc căn khớp. Tăng tốc quá cao có thể làm giọng thiếu tự nhiên.
- Thanh Preview dùng icon Qt và nút bo góc với màu nền thống nhất.
- Đây là bản nâng cấp có trọng tâm; chưa phải tái thiết kế toàn bộ workspace/timeline.
- Chưa xác nhận runtime trên Windows và chưa chạy inference VieNeu thực tế.


---

## docs/archive/UPGRADE_8.5_AUDIT.md

# VNVoice Studio 8.5 — Recoverable Tasks

## Đã sửa
- `enqueue()` hỗ trợ callback `on_error` theo từng tác vụ.
- Worker lỗi sẽ gọi callback phục hồi trước khi hiển thị hộp thoại lỗi.
- Tạo lồng tiếng luôn bật lại nút sau thành công, lỗi worker hoặc lỗi đồng bộ trước khi enqueue.
- Nút có nhãn đang chạy và trở về nhãn mặc định sau lỗi.
- Trạng thái toàn cục phân biệt lỗi có thể thử lại, thay vì chỉ “CẦN KIỂM TRA”.
- Ngoại lệ từ callback thành công được xử lý và báo lỗi thay vì bỏ qua.

## Rà soát mã nguồn và rủi ro còn lại
- `main.py` vẫn là controller lớn, cần tách thành các controller riêng để giảm nguy cơ lỗi vòng đời UI.
- Hàng đợi vẫn chỉ hỗ trợ tuần tự; chưa có pause/resume thực sự cho mọi worker.
- Worker không hỗ trợ timeout và hủy cưỡng bức an toàn cho mọi loại tác vụ.
- Tạo dubbing tổng hợp toàn bộ câu trước khi kiểm tra độ vừa timecode, có thể tốn thời gian nếu lỗi ở câu cuối.
- Cache/cấu hình cần xác minh riêng khi thay đổi giọng, tốc độ và giới hạn căn khớp.
- File đầu ra dubbing đang ghi trực tiếp vào đích, nên cần nâng cấp xuất tạm + atomic rename để bảo vệ bản tốt khi render thất bại.
- Chưa có kiểm thử runtime PySide6 trên Windows 11; cần kiểm thử thao tác sau lỗi thật.

## Kiểm thử thủ công trên Windows
1. Nạp video và phụ đề có câu dài, chọn giới hạn căn khớp thấp để cố ý gây lỗi.
2. Xác nhận hộp thoại lỗi hiện nguyên nhân và nút tạo lồng tiếng bật lại.
3. Tăng tốc độ 1.25x, điều chỉnh giới hạn hoặc sửa câu, bấm tạo lại.
4. Thử hủy tại hộp thoại xác nhận và kiểm tra nút vẫn có thể bấm.
5. Kiểm tra file WAV/video đã xuất thành công trước đó không bị ghi đè bởi tác vụ lỗi.


---

## docs/archive/UPGRADE_8.6.md

# VNVoice Studio 8.6 — Checkbox & Dubbing Recovery

- Checkbox dark theme: SVG indicators with clear blue checkmark and contrast; apply in startup and theme updates.
- On dubbing failure, identify cue number in error and scroll/select corresponding subtitle row; retry remains enabled.
- Dubbing planner borrows free gap after cue until next cue/video end, never overlays next dialogue.
- Export WAV to temporary sibling file and replace destination only on success.
- Impossible cues (e.g. 5.12 s of speech in 1 s with no adjacent free gap) still require manual shortening, timing edits, or a different narration; audio is not clipped or forcibly overlapped.
- Historical tests asserting audio may extend beyond the video are incompatible with timestamp-locked dubbing; these remain failing and must be rewritten to the new requirements.
- Not validated on Windows GUI or with user's actual source project.


---

## docs/archive/UPGRADE_8.9.md

# VNVoice Studio 8.9 — Timecode-First / Karaoke / Preview

- Added **Ưu tiên timecode tuyệt đối** alignment mode. Per-cue timestamps remain fixed; FFmpeg atempo shortens the speech to fit available time. This mode can sound unnatural at high speed; it never silently truncates words.
- Retained Safe (1.3x), Custom, and Off modes.
- Added three ASS karaoke effects: step (\\k), smooth sweep (\\kf), and outline (\\ko). Timing is distributed evenly by word and is **not** phoneme-aligned.
- Added StudioCheckBox with its own QPainter checkbox rendering for video controls to avoid Qt stylesheet indicator conflicts.
- Replaced video preview Play/Pause, Mute and Fullscreen glyphs with custom vector-painted icons and highlighted primary play control.
- Fixed timing plan to report the expected actual audio duration instead of filling each entire available slot.

## Limitations

- Strict timecode mode may require large tempo ratios for long translations; quality will suffer. Users should shorten translated lines for best results.
- No automatic rewriting or forced phoneme-level alignment is included.
- GUI appearance and full end-to-end render are not yet validated on Windows 11.
- Source-video hard subtitles remain in the image; adding new subtitles may overlay them.


---

## docs/archive/UPGRADE_9.0.md

# VNVoice Studio 9.0 – Compact Preview & Karaoke Timing Patch

## Thay đổi thực tế
- Thu nhỏ nút Preview về 27–28 px và icon 15 px, giảm khoảng cách.
- Thay `StudioCheckBox` kế thừa `QCheckBox` bằng `QToolButton` có trạng thái chọn tự vẽ, tránh mọi xung đột với `QCheckBox::indicator` và QSS toàn cục. Chỉ áp dụng hai ô Phụ đề / Phụ đề cứng ở Video Studio.
- Sửa mất viền chữ khi karaoke Preview đổi màu: chỉ cập nhật foreground, giữ định dạng outline.
- Chế độ `sweep` Preview tô dần ký tự trong từ (xấp xỉ); `step` tô theo từ.
- Khi xuất ASS, thời lượng karaoke được phân bổ có trọng số theo độ dài từ thay vì chia đều hoàn toàn. Đây chỉ là ước lượng; KHÔNG phải forced alignment với âm thanh.

## Đề xuất cho bước tiếp theo: Subtitle Pipeline v2
1. Parse SRT/ASS/VTT vào một mô hình Cue chuẩn, lưu cả timecode gốc và bản chỉnh sửa.
2. Phát hiện cue trùng, overlap, thời lượng 0, CPS quá cao, subtitle cứng trong video, và lớp phụ đề trùng khi xuất.
3. Khi có WAV lồng tiếng: dùng ASR/forced alignment hỗ trợ tiếng Việt để lấy mốc từ thực tế, sau đó dựng ASS karaoke bằng mốc từ thay vì chia đều.
4. Cho phép xem trước khung hình được render bằng chính libass/FFmpeg để đảm bảo giống file xuất.
5. Chạy preflight toàn bộ trước khi render, cho phép sửa từng câu và tái tạo cache có chọn lọc.

## Kiểm thử
- Chạy được các kiểm thử pure-Python về thời lượng karaoke, chế độ căn khớp và xuất ASS.
- Chưa kiểm tra GUI thực tế vì môi trường tạo gói không có PySide6.


---

## docs/archive/UPGRADE_9.1.md

# VNVoice Studio 9.1 — UI & dubbing recovery patch

- Removed experimental Karaoke sweep and outline options. Basic word highlighting remains.
- Fixed Preview control button size overrides in the last-applied QSS (38px minimum was overriding the 28px fixed request). Buttons now use 24–25px fixed sizes, with 13px icons, while preserving the overall preview control bar size.
- Added a separate collapse/expand control for the speaker assignment panel. It is collapsed initially and fully hidden rather than merely disabled.
- Gave custom painted checkbox a distinct style and height to avoid global QToolButton styling conflicts.
- Set timecode-first (strict) as default for new UI sessions; safe, custom and off remain selectable. Strict alignment may produce unnaturally accelerated speech on short subtitle slots.
- Fixed 'off' mode rejecting intentionally overlapping audio during final audit; video-end overflow still blocks export.
- Removed duplicate audio track buffer allocation.

## Verification

- Python compileall passed.
- Focused alignment tests passed; full suite has 5 legacy/incompatible tests (four expect old behavior allowing audio beyond subtitle/video duration; one expects old navigation layout).
- No Windows GUI playback or end-to-end VieNeu/FFmpeg rendering verified here.

## Known limitations

- Very short timecodes can require extreme speech acceleration. For best quality, shorten translated text or adjust subtitles; timecode-first prioritizes timing, not naturalness.
- Karaoke basic highlight uses estimated word timings, not forced alignment.
- Additional UI theme conflicts may remain until Windows screenshot/regression testing.


---

## docs/archive/UPGRADE_9.2_SPEAKER_CASTING.md

# VNVoice 9.2 — Speaker Casting (CPU offline)

## Đã triển khai
- Bốn tùy chọn mặc định bật trong **Nhận dạng & Dịch sub**: diarization, phân tích đặc điểm giọng, gợi ý giọng TTS, đánh dấu kiểm tra.
- Sau Whisper, tự gọi diarization **khi đã cấu hình mô hình pyannote local**; nếu thiếu, hiển thị hướng dẫn và vẫn giữ phụ đề, không làm hỏng tác vụ.
- Trích mẫu tiếng nói từ từng speaker bằng FFmpeg, phân tích F0 cục bộ trên CPU. Nhãn *thiên nam / thiên nữ* chỉ là gợi ý đặc điểm âm học, không phải giới tính thực. Trường hợp mơ hồ được đánh dấu chưa xác định.
- Đề xuất giọng TTS **chỉ khi tên giọng trong thư viện có nhãn nam/nữ rõ ràng**. Không tự động gán bừa giọng.
- Đồng bộ lựa chọn giọng vào bảng **Phân vai & Quản lý nhân vật** của Video Studio, cho phép chỉnh sửa. Kết quả lưu JSON theo đường dẫn video trong thư mục PROJECT_DIR, không lưu token.

## Thiết lập
1. `uv sync --extra subtitle_offline --extra speaker_diarization` (cần Internet khi cài phụ thuộc lần đầu).
2. Tải trước mô hình pyannote có quyền truy cập hợp lệ vào thư mục trên máy. Trong PowerShell: `$env:VNVOICE_DIARIZATION_MODEL='G:\\Models\\pyannote-local'` (đổi thành thư mục thực tế).
3. Chạy `uv run vnvoice`. Nạp video → Nhận dạng hội thoại. Nếu thiếu mô hình local, có thể dùng nút phân vai thủ công và tải model sau.
4. Xem cột Nhân vật của bảng phụ đề, bảng giọng ở Video Studio. Sửa thủ công khi cần; cấu hình được lưu theo video.

## Giới hạn và lưu ý
- Nhận dạng người nói bằng pyannote là bước độc lập với Whisper; yêu cầu model pyannote đã tải và phù hợp phiên bản cài đặt.
- Phân loại giọng dùng pitch heuristic, **không phải mô hình phân loại giới tính đã được kiểm định**. Tiếng ồn, nhạc nền, giọng trẻ, giọng diễn xuất và nói chồng có thể sai.
- Việc gán tên nhân vật thật từ nội dung phim chưa tự động suy luận.
- Chưa kiểm thử GUI và hiệu năng thực tế trên Windows 11; không cam kết mô hình pyannote chạy tốt trên mọi máy CPU.


---

## docs/archive/UPGRADE_9.3_ASR.md

# VNVoice Studio 9.3 — ASR Sensitivity

- Added three selectable Silero VAD profiles to the Recognition & Translation tab: Balanced, High sensitivity, Noise reduction.
- Added conservative deterministic decoding and hallucination silence detection in faster-whisper.
- Default behavior remains Balanced; high sensitivity may increase false positives.
- Does not claim higher diarization accuracy or add automatic second-pass ASR.
- CPU performance and Windows UI not yet validated.
- Model download still required on first use.


---

## docs/archive/UPGRADE_9.4.md

# VNVoice Studio 9.4 – UI & Credentials

## Đã thay đổi
- Icon vector tự vẽ cho các mục sidebar, kích thước 23 px, nhãn menu gọn hơn.
- Thanh tác vụ: hai nút có giới hạn chiều rộng 168/148 px, cao 32 px; thanh tiến trình gọn.
- Nguồn video/thuyết minh/phụ đề: chuyển QGroupBox checkable thành QToolButton có mũi tên + vùng nội dung ẩn/hiện, ghi nhớ trạng thái bằng QSettings. Không xóa đường dẫn khi thu gọn.
- Gemini API key: nút Lưu/Xóa, lưu bằng Python keyring (Windows Credential Manager), sử dụng key đã lưu khi ô nhập để trống. Không ghi vào dự án hoặc QSettings.

## Chạy
`uv sync` rồi `uv run vnvoice`.

## Kiểm tra
- Python compileall: đạt.
- Pytest với PYTHONPATH=src: 51 bài đầu đạt, dừng tại `test_long_line_preserves_tail` do bài kiểm thử cũ yêu cầu cho phép lời thoại vượt timecode; cơ chế căn khớp mới cố ý báo lỗi. Chưa chạy thử giao diện trên Windows.
- Không thay đổi pipeline nhận dạng/diarization.

## Lưu ý
- Không tự sao chép API key vào log hay file cấu hình. Nếu Windows Credential Manager không khả dụng, ứng dụng báo lỗi và key vẫn chỉ ở ô nhập.
- Nên kiểm tra trực quan icon/menu, bố cục và thu gọn panel ở các mức DPI Windows 100%, 125%, 150%.


---

## docs/archive/UPGRADE_9.5_UI_LAYOUT.md

# VNVoice Studio 9.5 — UI Layout Repair

## Changes
- Speaker casting collapsible header now shares the source panel's dark, outlined style, arrow, and 31px height.
- Compact navigation reserves 82px for icons and the vertical scrollbar; page width is reallocated to content.
- Audio player, stop-after-segment, output preview, queue status and progress now share a single compact dock. Playback controls are only visible when the player is expanded.
- Tasks view grows up to 1200px, with interactive columns, a stretchable output column and a taller history table. The previous 1:1:1 horizontal stretch allocation was removed because it constrained the task content to roughly one third of the available width.

## Verification
- Python compilation passed.
- 51 existing tests passed before the first known legacy test failure (`test_long_line_preserves_tail`, whose expected overflow behavior conflicts with the current timecode-fit validation).
- Qt GUI rendering could not be exercised in this environment because PySide6 is not installed. Verify 100%, 125%, 150% DPI and 1280x720 / 1920x1080 window sizes on Windows 11.

## Known limitations
- This update is focused on UI layout; TTS, speaker casting, ASR and video render algorithms were not changed.


---

## docs/archive/UPGRADE_9.6.md

# VNVoice Studio 9.6 — Player Toggle & Source Clearing

- Đồng bộ màu, bo góc của nút Trình phát âm thanh với nút nguồn video.
- Thêm nút × vào nguồn Video, Thuyết minh và Phụ đề để bỏ file mà không xóa file trên ổ đĩa.
- Khi bỏ video, làm mới preview, phụ đề và phân vai sau khi xác nhận.
- Khi bỏ phụ đề, xác nhận trước khi xóa bảng phụ đề và dữ liệu phân vai.
- Khi bỏ thuyết minh, chỉ xóa đường dẫn.
- Kiểm tra cú pháp Python thành công. Chưa chạy kiểm thử GUI Windows.


---

## docs/archive/UPGRADE_9.7_TIMECODE_DIRECTOR.md

# VNVoice 9.7 — Timecode Preview & Director Offline

- Sửa `_video_update_style_preview`: không vẽ phụ đề được chọn khi vị trí video chưa nằm trong khoảng [start_ms,end_ms).
- Khi chọn một hàng phụ đề hoặc thay đổi kiểu chữ, Preview kiểm tra timecode thực tế trước khi vẽ.
- Thêm cột `Biểu cảm / cách đọc` trong Đạo Diễn, phân loại bảo thủ theo ngữ cảnh gần lời thoại. Đây là gợi ý quy tắc, không phải mô hình NLP, không tự động xác nhận.
- Không sửa SQLite schema hay thay đổi dữ liệu lời thoại gốc.

Giới hạn: Chưa kiểm thử trực quan trên Windows, chưa xác nhận mọi nguồn video/SRT; hiện chưa sửa offset do FFmpeg hay subtitle track ngoài. Bộ phân tích không suy luận chính xác mọi trường hợp đại từ, lời dẫn phức tạp hoặc phủ định.


---

## docs/archive/UPGRADE_9.9_README.md

# VNVoice Studio 9.9 — Sherpa primary / Nemotron opt-in

This is an **integration patch**, not a validated fully offline distribution.

- Removes pyannote.audio runtime dependency and Community-1 downloader.
- Sherpa ONNX is primary. Copy compatible licensed `segmentation.onnx` and `embedding.onnx` to `portable_models/sherpa/` before build. The selected Sherpa wheel API and model pair must be tested on Windows.
- Smart fallback prompts on Sherpa failure; Nemotron always requires confirmation.
- Nemotron **model runner is NOT included**. Supply a tested local executable through `VNVOICE_NEMOTRON_ADAPTER`. It must accept `--audio`, `--num-speakers`, `--offline` and output JSON list of `{start_ms,end_ms,speaker}`. The UI will not silently start Nemotron.
- Preference persists via QSettings; default Smart.
- `uv sync --python 3.11 --extra build --extra tts_vieneu --extra subtitle_offline --extra speaker_diarization --extra ocr`
- `uv run --no-sync vnvoice`
- Packaging remains named 9.8 internally; full version bump, offline model download automation and inference validation remain to be completed.
- The original build script's VieNeu model integration is also not fully validated.

## 14.1.1 — Unified Runtime Compatibility
- Worker-local adapter maps SpeechBrain legacy use_auth_token to modern Hub token; no site-packages edits.
- Pyannote reads WAV via SoundFile and receives channel-first float32 tensor; uses cached Hugging Face authentication.
- Retains selected Whisper model and Adaptive ASR policies; no dependency changes.
- Verification: 15 targeted tests passed (mocked AI pipeline, actual WAV fixture); Windows inference remains unverified.

## 14.2.0 — Smart Media Optimization
- Source-aware FFmpeg encoding in the active subtitle-removal workspace: automatic bounded sample trials, quality/balanced/compact/H.264 profiles, audio stream copy, atomic output.
- Auto mode targets source video bitrate when available, with bounded CRF; not a hard size limit or objective quality guarantee. HDR metadata and VFR fidelity not certified.
- No dependency changes; retains 14.1.1 compatibility fixes. Linux FFmpeg regression: 12 passed. Windows GUI and real AI inference not tested.
# 15.6 Runtime Resource Manager
- Removed autonomous GUI builder and voice refresh hook; video workspace has exactly two existing tabs. Autonomous Python engine remains available programmatically, not exposed as a new GUI.
- Process-local reentrant lock coordinates TTS, ASR and diarization. Release cached TTS before ASR/diarization. No cross-process RAM guarantee.
- ASR CPU budget respects affinity where supported. Adaptive retries read only required PCM windows, not entire audio again.
- Existing dependency report includes available RAM and process RSS when psutil is installed.
- Existing checkpoints preserved. No new universal crash recovery or real-model performance benchmark.
- Windows GUI and real AI models require validation on target machine.


## 15.7 — Professional Workspace Pro
- Compact navigation and header; accessible horizontal overflow when necessary.
- Flexible task dock widths; progress percentage separated from stage text.
- Tab overflow navigation; no new tabs.
- GUI runtime verification pending (PySide6 unavailable in build environment).

## 16.0 – Unified Studio
- Batch settings in existing task center: offline translation, speaker grouping, dubbing, burn subtitles, removal including Pro V2, encoding, precise adaptive ASR.
- Preflight offline language and Tesseract for selected stages; preserve legacy checkpoint identity for default options.
- No new navigation tab. Shared ROI uses source pixels and must fit each video; gender voice mapping applies only to gender mode.
- Limitations: no Windows GUI/model end-to-end validation; no new temporal AI reconstruction; batch uses common settings and sequential execution.

## 16.1
- Precision word-gap splitting; conservative speaker assignment; SpeechBrain fallback; ASS Name round trip; UTF-8 worker output. New batch checkpoint namespace to avoid stale recognition.

## 16.2
- Live wallpaper panel opacity and independent window opacity controls in Settings. Defaults 100%; persisted on Save.
- No AI engine changes. GUI not tested: PySide6 unavailable in build environment.

## 16.3 – System Optimization Pro (engineering build)
- Atomic JSON writes with unique temporary files and fsync; corrupt production manifests retained for diagnosis.
- Rebuild invalid cached stages; validate speaker labels, ASS and dubbing duration.
- Unique temporary WAV cache writes and basic PCM size validation.
- Adaptive CPU encoder thread budget; quality CLI uses package version.
- Existing AI engines and UI retained. Windows and real AI quality not verified; legacy regression failures remain.

## 16.4 – Stability & Quality (engineering build)
- Preserve speaker and karaoke metadata during translation and production checkpoints; JSON retains millisecond timing.
- Validate subtitle bounds and cache voice reference signatures; probe source duration once per run.
- Align soft/automatic preview with export; warn on identical preview bytes.
- Prevent lock-file growth; hide hardware encoder probe console on Windows.
- Update six stale test expectations (four version, one dependency, one equal-speaker ambiguity); retain eight unresolved layout checks.
- No AI backend migration or Windows GUI verification.

## 17.0.0rc1 – Release candidate
- Fix saved workspace bounds; remove OCR/OpenCV Pro from desktop removal selector and dispatch; preserve legacy backend and document OCR.
- Suppress Windows console for FFmpeg preview/probe calls.
- Reconcile contradictory historical static layout assertions; retain tests and add two release guards.
- 340 passed, 1 skipped. Final blocked by missing model/runtime and Windows validation. See reports/17.0rc1-validation.txt.

RC2: Sherpa ONNX default; legacy compatibility retained; model inference not verified.

## 17.0 RC5.1 (17.0.0rc5.post1)
- Retry transient read/network failures and model discovery HTTP 503 with bounded backoff.
- Restore diagnostic and translation status after errors; preserve model selection on failed discovery.
- Use model-specific thinking configuration for connection probe; retain validated partial split checkpoints.
- Targeted tests: 7 passed. Live API, Windows GUI and full regression not verified. Exact countTokens, quota ledger, cancellation during network waits and automatic fallback are not implemented in this patch.

## 17.0 RC6 – Intelligent Gemini Engine
- CountTokens preflight with local estimate fallback; model limits from discovery session.
- SQLite local usage ledger, RPM pacing (default 7), optional TPM/RPD limits via existing translation panel. Limits apply per key fingerprint/model, not whole Google project. CountTokens and discovery calls are not included in generation quota ledger.
- Actual usageMetadata stored when available; no raw API key or subtitle text in ledger. Failed requests conservatively count toward local limits.
- No automatic paid-model switching. Quota settings apply to current process only. Existing checkpoints retained.
- Windows GUI and live Google API require user-side validation.

## 18.0 RC1
Xem [phạm vi nâng cấp](18.0_STATUS.md).

## 18.0 RC2 – Core Stability
- Unified GUI FIFO for direct and queued tasks; close guard covers both.
- Handle worker result/error directly in GUI slots before advancing queue; preserve cancellation token until next task.
- Close confirmation clears pending in-memory tasks; cancellation remains cooperative.
- Prevent Whisper download monitoring from starting while another task is queued.
- Extract shared vector icon helpers into ui_icons.py.
- Four headless queue regression tests; Windows/Qt runtime not verified.

## 18.0 RC3 — Professional Workspace (incremental)
- Responsive navigation with width hysteresis and persisted preference; compact header.
- Shared bounded preview geometry for video and subtitle removal; form wrapping for clone, video and settings.
- Five new pure logic tests; updated one static guard to follow the extracted helper.
- Windows/PySide6 visual and DPI validation remains outstanding; no full timeline redesign in this release.

## 18.0 RC4
- Conservative onset correction, complete word coverage guard, metadata preservation, bounded precise retry and PCM compatibility.
- Three regression tests; see reports/18.0rc4-validation.txt.

## 18.0 RC5 – Intelligent Character Director
- Indexed cue/turn matching and conservative embedding support guard; reuse assessments in UI.
- Reject mixed pitch distributions and overlapping speaker samples; hide FFmpeg console on Windows.
- Avoid duplicate full-length mono allocation in Sherpa; handle missing source during casting restore.
- Five regression tests. Existing modes and engines retained. Manual label locking, cross-episode identity and real-model accuracy validation remain pending.

## 18.0 RC6 – Adaptive TTS & Dubbing
- Validate decoded mono PCM voice samples before caching and reuse; reject silent or incomplete audio.
- Invalidate legacy dubbing cache namespace; skip redundant tempo processing at 1x.
- Reject audible overflow instead of silently trimming speech; attenuate overlapping track peaks globally rather than hard clipping.
- Atomic output with unique temporary file, cancellation checks during export and cleanup on failure.
- 380 passed, 1 skipped (Linux regression suite; no real model or Windows GUI verification).

## RC6.1
Custom interactive Video Studio timeline, collapsible advanced options, roadmap and requirements tracking. GUI validation pending.

## 18.0 RC6.2
- Actual source video thumbnails and original audio peaks, background extraction and bounded in-memory cache.
- Installer transcript, default OCR Python extra, optional models and full tests, strict import and Qt smoke checks.
- Windows execution, Qt interaction and model inference remain unverified.

RC6.3: matched collapsible controls; short cue and forced move, keyboard nudge, cursor-anchored zoom, aspect-preserving thumbnail tiles, narration waveform track, persistent uv PATH, CPU torch check.

## RC6.4
Rounded subtitle clips; bounded advanced settings panel; viewport timestamp thumbnail extraction with debounce and bounded cache. Windows GUI latency and model inference remain unverified.

## 18.0 RC6.5
Remove nested fixed-height options scroller; use existing page scroll. Sherpa model preflight before queue, explicit Sherpa model download and default supported model bundle. Visible-range original audio waveform (512 bins). Windows GUI and model inference remain unverified.

## RC6.5 HTTPS repair
- Shared verified TLS context for Sherpa, FFmpeg and urllib AI requests; certifi and optional custom CA.
- Native TLS for uv installation.
- See reports/RC65_SSL_VALIDATION.md.

## RC7 development — Audio Mixer
- Added offline three-source audio mixing, independent gain, optional sidechain ducking, optional single-pass loudness normalization, peak limiter, atomic WAV export and Audio workspace controls.
- Kept existing video rendering and all previous features unchanged.
- Not a completed RC7 release; Windows/model and full scope acceptance pending.

## RC7 development — Sherpa automatic group recovery
- Automatic Sherpa diarization preserves all detected groups, including >12, without a second forced clustering pass or supervisor rejection. Manual count remains 0–12; other backends unchanged.
- Video Studio warns about excessive groups and skips automatic TTS voice binding for that result. Manual review is required; no accuracy claim is made.
- Full regression: 409 passed, 1 skipped; synthetic mocked Sherpa results only, no real ONNX inference or Windows GUI acceptance. RC7 backlog remains open.

## RC7 development — Speaker & Timing Intelligence
- Added per-cue speech timing diagnostics, separated continuous VAD regions for cues up to 30 seconds, selective direct classifier retry and persistent label locks keyed by exact unique cue and label.
- Added stale-result guard after legacy acoustic profile stage. No automatic timecode editing. Model inference and Windows GUI acceptance still pending.

### RC7 development — Smart Install & Preview Cache
- Added SCAN_ENVIRONMENT.bat, INSTALL.bat -ScanOnly and -Offline; reuse existing Python 3.11 and discover runnable FFmpeg/FFprobe pairs in common local locations.
- Added bounded persistent viewport thumbnails and waveform cache. Targeted tests: 19 passed; full regression incomplete. Not an accepted RC7 release.

## RC7 Task Workflow Review development
Shared queue cancellation and worker guard, Gemini progress/resume, per-request translation snapshot, and atomic audio tools. See reports/TASK_WORKFLOW_REVIEW.md.

## RC7 – Subtitle Removal Workspace
- Compact inspector, visual timed regions, four removal modes, spinbox geometry, bounded preview cache. See reports/RC7_SUBTITLE_REMOVAL_WORKSPACE.md.

### RC7 – Removal Viewport Fix
- Tách vùng cuộn tab video; giới hạn canvas theo tỷ lệ ảnh và chiều cao khả dụng. Xem reports/RC7_REMOVAL_VIEWPORT_FIX.md.

### Smart Subtitle Extraction development
Added optional video OCR workspace and local extraction pipeline; see reports/SMART_SUBTITLE_EXTRACTION.md. No required dependency changes.

### 18.0.5rc2 — Preview, Session & Timeline Reliability development
Fix video opening NameError, preview retry and media errors, session recovery and OCR result import. Add actionable timeline icons and optional role column; keep existing engines and workflow. See reports/RC7_PREVIEW_SESSION_RELIABILITY.md.

### RC7 OCR Review & Checkpoint Reliability (development)
- Offline OCR sample review, explicit full rescan and validated checkpoints; clearer empty-result diagnosis. See reports/RC7_OCR_REVIEW_CHECKPOINT.md.

### RC7 OCR Timing Refinement (development)
- Optional local 24 Hz second pass with conservative transition validation, shared boundaries and separate progress. See reports/RC7_OCR_TIMING_REFINEMENT.md.


### RC7 — Translation cleanup
- Removed OPUS-MT INT8 UI, runtime, converter and installer route at user request (translation quality). Existing model files are not deleted. Gemini and HY-MT retained. HY-MT preflight checks local model and executable before queuing. Previous roadmap gates remain open.

## RC7 HY-MT CPU Provisioning
Automatic opt-in installation of pinned llama.cpp CPU runtime and HY-MT GGUF, checksum validation, resumable download, GUI preparation button. Removed remaining unused OPUS conversion script. No dependency changes.

### RC7 Adaptive Performance (development)
- CPU profiles and RAM diagnostics; bounded exact OCR and HY-MT translation caches. See reports/RC7_ADAPTIVE_PERFORMANCE.md.

### RC7 – Batch OCR & Friendly Workspace
- Tesseract quét nhóm tối đa 8 ảnh, giữ độ phân giải và tần suất; phân trang TSV, cache ảnh trùng chính xác, hủy tiến trình và giữ checkpoint. Đổi khóa checkpoint Tesseract cũ vì chế độ nhóm không dùng xấp xỉ ảnh gần giống.
- Sắp lại nhóm OCR, tiếng Việt dễ hiểu, icon chức năng, thanh dòng thời gian gọn hơn.

### RC7 Manual Timing Workspace
- Move uniform subtitle offset to editor's Check / Align menu; require explicit confirmation and validate bounds.
- Preserve speaker metadata in legacy shift helper; update timeline and autosave after manual correction.
- Preserve OCR Batch Recovery and all cumulative backlog.

## RC7 Integration & Recovery (development)
- Add HY-MT per-cue durable checkpoints and reuse of completed translations.
- Add explicit OCR-to-removal region schedule transfer with stale source guard.
- Declare RapidOCR optional dependency, preserve installed extra in installer, verify model checksums, connect provisioning cancellation/progress.
- 27 targeted tests passed on Linux/Python 3.13. Windows/Python 3.11 and real AI models not verified; no complete release acceptance.

## RC7 OCR Selective Verification development build
- Optional cross-engine recognition on uncertain/blank samples; batch OCR during timing refinement; added regression tests. No new dependencies.

## 18.0.5rc4 — RC7 development
- Persistent task ownership and safe recovery; offline acceptance metrics for manually paired cues.
- See reports/RC7_OWNERSHIP_ACCEPTANCE.md for test scope and remaining gates.

## 18.0.5rc8
- Extend timed subtitle removal and OCR transfer schedules from 32 to 256 intervals, with bounded ROI groups and balanced FFmpeg expressions.

## 18.0.5rc9 — Advanced Region & Timeline (development)
- Timed removal accepts up to 2,048 intervals and 128 consecutive ROI groups; FFmpeg filter graph is stored in a temporary file for scheduled export and preview, avoiding the Windows command-line length limit. Temporary graph cleanup is explicit.
- Manual ROI interpolation between consecutive list entries creates stepped intermediate regions; it is not automated tracking and may process formerly empty gaps by design.
- Playback no longer changes the selected editor row silently. Subtitle rendering uses the active cue's coordinates and protects against dragging an active caption onto a different selected row. Timeline rejects locked, invalid and unchanged edits.
- 562 passed, 1 skipped on Linux/Python 3.13.5/FFmpeg 7.1.5. Windows, actual AI inference and portable offline release are not certified.

## 18.0.5rc10 — OCR Single-frame Recovery (development)
- Recover missing Tesseract TSV page records even after batch splitting, using file input and independent plain-text recognition if necessary. Preserve frame order; text without confidence is marked for review. No new dependencies.

## 18.0.5rc12 — Native Window & Startup Diagnostics
- Added START_VNVOICE.vbs (pythonw), persistent startup/task error logs, native frame-aware window recovery, monitor/work-area guards and Ctrl+Shift+F10.
- Suppressed console creation for remaining direct subprocess calls; full Linux regression 568 passed, 1 skipped. No Windows or RC7 acceptance claim.

## 18.0.5rc13 — Integrated Acceptance Candidate
Live gain/mute/solo preview, grouped cue inspector, sparse OCR moving region proposals, quality scoring including unpaired cues, GUI worker audit/lock, DPI matrix, portable builder updates. See RC7_INTEGRATED_ACCEPTANCE_VI.md for limits and acceptance steps.

## 18.0.5rc15 — Intelligent OCR Acceleration (development)
- Text subtitle stream extraction without OCR; up to 24-frame/16 MiB groups, selective crosscheck batching, shared OCR reader/cache, elapsed phase metrics, sparse ROI cache and portable OCR path fixes. Preview gain safety and quality acceptance CLI. See reports/RC7_OCR_ACCELERATION.md for actual evidence and remaining gates.
