> Lịch sử trước RC67: các hướng dẫn dịch offline trong tài liệu này đã hết hiệu lực.

# Lộ trình tích lũy RC7–RC9
Không thay thế BACKLOG.md, MASTER_ROADMAP.md, REQUIREMENTS_MATRIX.md hoặc các báo cáo cũ. Không đánh dấu nghiệm thu chỉ dựa vào kiểm thử tĩnh.

| Nhóm | Trạng thái / điều kiện nghiệm thu còn lại |
|---|---|
| OCR engine | Chuẩn bị RapidOCR có checksum; phải thử tải thật, suy luận chữ Trung/Anh, xác minh offline và Windows; Tesseract giữ nguyên; fallback tự động/đối chiếu độ tin cậy chưa có |
| OCR đầu ra | Nạp SRT, bảng, timeline từ bản trước; retry checkpoint trống; cần kiểm thử GUI, trạng thái riêng không có kết quả, ảnh ROI trong hộp thử |
| OCR timecode | Giữ adaptive 24 mẫu/s; còn PTS nguồn, câu ngắn bị bỏ sót, checkpoint tinh chỉnh |
| OCR vùng | Còn tự đề xuất vùng, bám chữ, chuyển vùng/thời gian sang xóa đa vùng có xác nhận |
| Xóa phụ đề | Giữ FFmpeg, nhiều vùng theo thời gian, không đưa OCR+OpenCV vào bộ xóa; cần benchmark chất lượng, hiệu suất, hình học preview |
| ASR | Giữ Whisper/VAD, căn chỉnh chữ và lời thoại riêng; cần benchmark timecode phim, căn chỉnh âm học |
| Phân vai | Giữ Sherpa, phân loại nam/nữ, gán giọng; cần hiệu chỉnh clustering và độ chính xác; Nemotron chỉ khi xác nhận, không pyannote |
| TTS | Giữ VieNeu ONNX, resume, thư viện giọng, audio/TTS batch, tài liệu, API; cần nghiệm thu suy luận, độ dài, lỗi hồi quy |
| Mixer / video | Giữ mute/solo, mastering hai lượt, audition và timeline; còn trộn realtime đồng bộ, Inspector đầy đủ, tách nền, căn khớp lồng tiếng |
| Dịch | Giữ Gemini, HY-MT; OPUS-MT đã loại theo yêu cầu. Cần thử model thật, resume, hủy và chất lượng |
| Runtime | Giữ checkpoint, hủy, tiến trình, bảo vệ file; cần hàng đợi bền vững, audit toàn bộ luồng |
| Giao diện | Giữ 4 track, responsive, các sửa preview, dark/light và cài đặt; cần nghiệm thu toàn tab Windows 11/DPI, không cắt chữ, không cuộn thừa |
| Cài đặt | Giữ UTF-8, uv, FFmpeg, chuẩn bị model; cần test dependency và cài Windows; RapidOCR extra có thể bị loại khi uv sync |
| RC8 | Quản lý dự án, automation, hàng đợi và lịch sử; chưa nghiệm thu |
| RC9 | Portable Offline gồm engine/model, FFmpeg, không CMD, thử máy sạch ngắt mạng; chưa nghiệm thu |

Ràng buộc Windows 11, CPU-only, RAM 16 GB, offline ưu tiên; không tự tải khi suy luận; giữ đầy đủ yêu cầu trong các tài liệu gốc.

## HY-MT provisioning
- Added explicit Windows x64 CPU runtime and GGUF download, fixed published SHA-256, partial-file resume, local runtime probe and inference test; no dependency changes.
- GUI button in translation workspace, not yet unified Settings manager. Actual downloads, Windows inference, portable bundle, translation-job checkpoint and quality benchmark remain pending. All earlier rows remain in force.

## Adaptive Performance (incremental)
- Implemented saved CPU budget presets for existing consumers (ASR, Sherpa, encoding, HY-MT); balanced preserves previous caps. Task page reports available RAM, process RSS and CPU budget, not measured CPU utilization.
- Task-local bounded exact-frame OCR cache in coarse and refinement passes, throttled progress updates; HY-MT bounded per-job cache keyed by exact text and speaker. No model or quality preset changes.
- Pending: adaptive scheduler based on live load, memory-pressure eviction, persistent Tesseract, native PTS, tracking, dual-engine verification, durable translation checkpoint, cross-task model/embedding caches, preview proxy, realtime mixer, real benchmark and Windows/Portable acceptance. All existing roadmap rows remain in force.

### Batch OCR & Friendly Workspace
- Tesseract batch CLI: triển khai, kiểm thử Linux; runtime native thường trú và benchmark phim Windows vẫn tồn đọng.
- OCR và timeline: cập nhật bố cục/thuật ngữ; nghiệm thu Qt Windows/DPI vẫn tồn đọng. Không xóa các mục cũ.

### Manual timing workspace (next development build)
- Implemented: explicit uniform timing correction from subtitle editor menu, no implicit ASR offset; rejects out-of-video shifts and preserves table metadata.
- Existing roadmap and backlog remain active: native PTS, missed short captions, automatic region tracking, OCR cross-check, RapidOCR dependency lifecycle, model lifecycle, mixer, speaker director, responsive Windows acceptance, RC8 automation and RC9 portable release.

### Integration and recovery development
- HY-MT: durable per-cue checkpoint keyed by exact cue metadata, language route and local model/runtime file identity; complete checkpoint bypasses model startup. Actual model inference and cancellation during individual HTTP inference remain unverified.
- OCR to removal: confirmed high-confidence OCR intervals in the user-selected fixed ROI can be transferred explicitly to FFmpeg timed regions, after confirmation. This is not automatic text localization or tracking; 32 disjoint interval limit retained. No OCR in the removal renderer.
- RapidOCR: declared optional extra, installer preserves it when detected in existing environment, SHA-256 preflight and preparation progress/cancellation connected. Manual uv sync without extra can still remove it. Windows dependency resolution and real inference not tested.
- No prior backlog rows closed solely by these changes. Remaining native PTS, short caption recovery, auto region localization/tracking, cross-engine verification, persistent OCR, adaptive resource scheduler, model lifecycle, speaker accuracy, cue inspector, synchronized realtime mixer, full responsive/DPI, RC8 and RC9 remain open.

### OCR selective verification & refinement batching
- Optional RapidOCR/Tesseract cross-check in coarse scan; high-confidence primary results skip secondary, recovered text is capped below review threshold, disagreements retain primary and lower confidence. Separate checkpoint identity. Secondary readiness verified before scan. No automatic fallback on runtime failure.
- Refinement windows now use bounded batches for Tesseract and exact-image cache for both engines. Timing remains on sampling grid; cross-check is coarse-pass only.
- All prior outstanding items remain open, including native PTS, automatic region tracking, persistent runtime, Windows GUI/DPI, real model acceptance, RC8 and RC9.

### RC7 source PTS refinement & checkpoint
- Optional boundary refinement uses original decoded frame timestamps instead of a 24 FPS grid; tested with synthetic VFR media against ffprobe. Bounded 2-second, 240-frame, 64 MiB window; failure explicit if exceeded or PTS cannot be paired. No new dependency.
- Atomic per-boundary checkpoint with rescan and overlap safeguards. Initial coarse scan is unchanged. All previous open requirements remain active; see reports/RC7_PTS_RESUME.md.

### 18.0.5rc6 — ASR runtime safety
See reports/RC7_ASR_RUNTIME.md. All existing pending acceptance gates remain open.

### 18.0.5rc7 — Dubbing, Speaker & Workspace Safety
Incremental safety changes in dubbing, speaker candidate sampling and workspace result handling. See reports/RC7_DUB_SPEAKER_WORKSPACE.md. Earlier acceptance gates remain open.

### 18.0.5rc9 — Advanced Region & Timeline
Manual stepped ROI motion and file-backed extended removal schedules; editor selection isolated from playback; 562 regression tests passed, 1 skipped. No prior open acceptance gate closed solely by these changes. See reports/RC7_ADVANCED_REGION_TIMELINE.md.

### 18.0.5rc10 — OCR Single-frame Recovery
Batch and single-frame fallback improved; 19 targeted tests and 563 regression tests passed, 1 skipped. Windows reproduction not verified. Prior acceptance gates remain open.
