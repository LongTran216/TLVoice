# Thiết kế sản phẩm tổng thể – VNVoice RC1093

## 1. Tóm tắt quyết định

RC1093 kế thừa workspace Ghép video & audio / Long Video Composer và Adaptive TTS của RC1092. Không thay engine TTS, mô hình âm thanh, precision hoặc chất lượng encode. Trọng tâm bản nâng cấp là độ tin cậy của đầu vào slideshow và tính chính xác của timeline trước khi bắt đầu tác vụ tốn CPU.

**Quyết định sản phẩm:** narration là nguồn thời lượng chuẩn; ảnh/video là lớp hình. Slideshow dùng manifest JSON với một trong hai dạng timeline: (A) `start/end` tuyệt đối, liên tục; hoặc (B) `duration` tuần tự. Không cho phép trộn dạng trong một manifest.

## 2. PO/PM & BA – nghiệp vụ

### Mục tiêu
- Người dùng có thể ghép narration với video, ảnh đơn hoặc slideshow 2–40 ảnh.
- Ảnh được phân bổ theo timecode narration hoặc theo thời lượng từng cảnh.
- Không khởi chạy encode nếu manifest sai, thiếu ảnh, timecode không hữu hạn, có khe hở/chồng lấn đáng kể hoặc tổng thời lượng không khớp narration.
- Giữ file nguồn, manifest và file đầu ra cũ khi tác vụ lỗi/hủy.
- Giữ nguyên Adaptive TTS RAM Balanced/cache Balanced và cơ chế checkpoint hiện hành.

### Luồng nghiệp vụ
1. Chọn narration; hệ thống probe thời lượng và xác nhận track hợp lệ.
2. Chọn nguồn hình: video, ảnh đơn hoặc manifest slideshow.
3. Nếu là manifest: đọc giới hạn kích thước, parse JSON an toàn, kiểm tra schema, đường dẫn và định dạng ảnh, timecode, transition và tổng thời lượng.
4. Tạo visual track 1280×720/25 FPS, H.264, tối đa 2 CPU threads; hoặc dùng video nguồn.
5. Trộn narration/nhạc/âm thanh gốc theo cấu hình hiện có.
6. Render vào file staging trong thư mục tạm cùng volume.
7. Kiểm tra fingerprint nguồn, duration, đúng một video/audio stream và độ lệch track.
8. Chỉ publish bằng atomic replace khi mọi gate đều đạt.

### Quy tắc dữ liệu
- `images`: 2–40 mục; mỗi `image` phải trỏ tới file có suffix ảnh được hỗ trợ.
- Dạng timecode: `start` và `end` bắt buộc cùng có mặt; `duration` không được xuất hiện. Điểm đầu nối với 0; các cảnh liên tục trong dung sai 2 ms.
- Dạng tuần tự: chỉ có `duration`; mỗi ảnh 1–3600 giây.
- `transition_seconds`: số hữu hạn từ 0–1 giây; mỗi cảnh phải đủ dài cho transition.
- Tổng timeline phải khớp narration trong sai số tối đa 0,75 giây khi `require_match=True`.
- Manifest tối đa 2 MiB; từ chối `NaN`, `Infinity`, boolean giả dạng số.

## 3. UX/UI – trải nghiệm

### Kiến trúc thông tin
- Workspace Long Video Composer tiếp tục là nơi chuẩn bị nhiều video/ảnh/audio, tạo manifest, Auto-Chapter Sync, xem timeline và preflight.
- Workspace Ghép video & audio tiếp tục là nơi ghép một nguồn hình với narration/nhạc, preview và xuất MP4.
- Không tạo tab slideshow riêng và không nhân đôi cài đặt TTS.

### User flow đề xuất
`Nguồn narration → Nguồn hình → Kiểm tra timeline → Preview/Preflight → Ghép & xuất → Kiểm tra đầu ra`

### Wireframe khung sườn
```text
┌──────────────────────────────────────────────────────────────┐
│ GHÉP VIDEO & AUDIO                                           │
├──────────────────────────────────────────────────────────────┤
│ NARRATION  [Chọn audio…]     [Nghe thử]  [Thời lượng: --]     │
│ NGUỒN HÌNH [Video / Ảnh / Slideshow JSON…] [Xem trước]        │
│                                                              │
│ TIMELINE / PREFLIGHT                                          │
│ 01  00:00.000 ───────────── 00:12.500  Cảnh 1   [OK]          │
│ 02  00:12.500 ────────────  00:25.000  Cảnh 2   [OK]          │
│                                                              │
│ ÂM THANH  [Nhạc…] [Âm lượng] [Duck] [Chuẩn hóa]               │
│                                                              │
│ Trạng thái: Đã kiểm tra nguồn · Khớp narration                │
│                                      [Ghép & xuất MP4]        │
└──────────────────────────────────────────────────────────────┘
```

Đây là bố cục định hướng, không phải tuyên bố rằng mọi thành phần wireframe đã được xây dựng thành UI mới trong RC1093. RC1093 ưu tiên hardening lớp dữ liệu/engine và giữ nguyên UI đang vận hành.

### Phản hồi lỗi
- Lỗi theo trường và mục ảnh cụ thể, không chỉ hiển thị lỗi FFmpeg tổng quát.
- Phân biệt: manifest không hợp lệ, thiếu ảnh, sai timecode, sai tổng thời lượng, nguồn thay đổi, lỗi encode, hủy tác vụ.
- Không hiển thị trạng thái thành công trước khi file staging được kiểm tra và publish.

## 4. Software Architect – Tech Lead

### Thành phần và trách nhiệm
- `long_video_workspace.py`: nhập nguồn, tạo manifest, Auto-Chapter Sync, timeline preview và preflight.
- `slideshow_engine.py`: parser/validator manifest, timeline math, filter graph và render slideshow.
- `video_mixer.py`: điều phối visual generation, audio mix, render, source integrity, track verification và atomic publish.
- `tts_memory.py` / `model_lease_policy.py`: quản lý admission RAM và vòng đời cache TTS; không thay đổi trong RC1093.

### Sơ đồ phụ thuộc
```text
LongVideoWorkspace / VideoMixer UI
              │
              ▼
       video_mixer.py ─────── TTS Adaptive (unchanged)
              │
       slideshow_engine.py
              │
       FFmpeg / FFprobe
              │
       staged MP4 → validate → atomic publish
```

### Tính toàn vẹn và tài nguyên
- Không nạp ảnh vào RAM toàn bộ; FFmpeg xử lý theo input stream.
- Giới hạn encoder ở 2 threads trong workflow mixer.
- Hủy tác vụ phải dừng subprocess và giữ đầu ra cũ.
- Fingerprint toàn bộ input trước khi publish; kiểm tra lại sau encode.
- Không tự bật CUDA/NVENC; 940MX không phải căn cứ để đổi backend TTS.

## 5. QA – rủi ro và tiêu chí nghiệm thu

| Rủi ro | Cách phòng vệ | Tiêu chí kiểm tra |
|---|---|---|
| JSON độc hại/quá lớn | Giới hạn 2 MiB, reject NaN/Infinity | Manifest vượt giới hạn hoặc số không hữu hạn bị từ chối |
| Timecode lệch | Continuity 2 ms, duration match | Gap/overlap >2 ms bị từ chối |
| Sai định dạng/thiếu ảnh | Kiểm tra suffix và file tồn tại | Không gọi FFmpeg khi input sai |
| Nguồn đổi giữa lúc render | Fingerprint trước/sau | Không publish kết quả stale |
| Hủy giữa encode | Cancelable subprocess + staging | Output cũ còn nguyên |
| Track A/V lệch | ffprobe duration/start validation | Sai lệch trong ngưỡng 250 ms |
| Hồi quy TTS | Giữ nguyên engine/policy + targeted tests | Adaptive admission/cache tests pass |

### Kết quả RC1093 hiện có
- 49 kiểm thử mục tiêu pass; compileall pass.
- Môi trường chạy Python 3.13.5, trong khi package yêu cầu Python 3.11.x. Chưa thể coi đây là xác minh runtime đúng chuẩn.
- Chưa kiểm thử GUI Windows, Portable Offline hoặc benchmark thiết bị Dell Vostro 5568 / 8 GB / 940MX.

## 6. Ngoài phạm vi RC1093
- Không thay đổi engine VieNeu-TTS ONNX/CPU, model, precision, sample rate hoặc voice quality.
- Không viết lại toàn bộ MainWindow/Long Video Composer.
- Không bổ sung editor timeline kéo-thả chi tiết cho từng ảnh trong bản này.
- Không tuyên bố nghiệm thu full test suite hoặc hiệu năng máy đích.
