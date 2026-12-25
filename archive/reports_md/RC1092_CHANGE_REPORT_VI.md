# VNVoice RC1092 – Slideshow theo timecode + giữ Adaptive TTS

## Kế thừa RC1091
- Giữ nguyên tính năng ảnh đơn, Mixer Pro, mastering, phụ đề, kiểm tra đồng bộ và cơ chế Adaptive TTS RAM Balanced / cache Balanced.
- Không thay precision, sample rate, chuẩn hóa âm thanh hoặc pipeline engine TTS.

## Mới trong RC1092
- Trường nguồn hình chấp nhận manifest `.json` để tạo slideshow 2–40 ảnh.
- Mỗi ảnh có thể khai báo `start` / `end` theo giây để đồng bộ trực tiếp với các đoạn narration; timecode phải liên tục, không chồng lấn hoặc bỏ trống, bắt đầu tại 0 và kết thúc gần thời lượng narration.
- Hỗ trợ dạng `duration` tuần tự cho workflow đơn giản; tổng thời lượng phải khớp narration.
- `transition_seconds` từ 0 đến 1 giây; chuyển cảnh nhẹ bằng fade-to-black/fade-in, tránh phụ thuộc bộ lọc xfade không ổn định trên một số bản FFmpeg.
- Giới hạn 40 ảnh, 1280×720, 25 FPS, H.264 veryfast, 2 luồng CPU; không sửa/xóa ảnh nguồn.
- Chụp fingerprint manifest và toàn bộ ảnh; kiểm tra nguồn không đổi trước khi công bố file đầu ra. Hỗ trợ hủy tiến trình FFmpeg.
- Bộ chọn file trong Video workspace nhận JSON manifest; phiên dự án tiếp tục lưu đường dẫn nguồn như trước.

## Định dạng manifest
```json
{
  "transition_seconds": 0.35,
  "images": [
    {"image": "images/scene_01.jpg", "start": 0.0, "end": 12.5},
    {"image": "images/scene_02.jpg", "start": 12.5, "end": 25.0}
  ]
}
```
Đường dẫn ảnh tương đối tính từ thư mục chứa manifest. Timecode tính bằng giây. `start` / `end` là lựa chọn ưu tiên khi cần khớp từng đoạn narration. Chuyển cảnh hiện là fade qua đen ngắn, không phải dissolve chồng hình.

## Kiểm thử
- `compileall`: PASS.
- Kiểm thử render video thực bằng FFmpeg: PASS.
- Kiểm thử slideshow nhiều ảnh + audio: PASS.
- Kiểm thử duration/timecode mismatch: PASS.
- Kiểm thử TTS Adaptive 8GB / cache / pause handoff: PASS trong nhóm test mục tiêu.
- Chưa chạy full test suite, chưa chạy GUI Windows, chưa benchmark trên Dell Vostro 5568 / 8GB / 940MX. Không tuyên bố đã xác nhận hiệu năng phần cứng thực tế.
