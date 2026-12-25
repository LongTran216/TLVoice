# VNVoice RC1091 – Ảnh tĩnh + video/audio và ổn định TTS

## Thay đổi
- Workspace video có trường **Ảnh tĩnh** (PNG/JPG/JPEG/WebP/BMP). Có thể dùng ảnh thay cho video nguồn; cần track thuyết minh để xác định thời lượng. Ảnh được hiển thị toàn khung 1280×720, contain/pad, 25 fps trong suốt thời lượng thuyết minh.
- Ảnh tĩnh được tạo thành video trung gian H.264 bằng FFmpeg, giới hạn 2 luồng CPU/preset veryfast, sau đó dùng pipeline phối âm, phụ đề, mastering, kiểm tra đồng bộ và công bố nguyên tử hiện có. File ảnh nguồn được fingerprint và kiểm tra không thay đổi. Tác vụ hỗ trợ hủy; tiến trình FFmpeg trung gian được dừng khi hủy.
- Đường dẫn ảnh được lưu/khôi phục trong phiên video. Không xóa hoặc sửa file ảnh gốc.
- TTS vẫn dùng VieNeu ONNX/CPU Adaptive, RAM Balanced, model cache Balanced. Thông báo tạm dừng do RAM nay nêu RAM khả dụng/tổng RAM đo được, ngưỡng thực tế, tình trạng nhả model và hướng dẫn tiếp tục từ checkpoint. Không đổi precision, sample rate, normalization hoặc chất lượng giọng.

## Kiểm thử
- `compileall` cho `src` và các test liên quan: PASS.
- Nhóm test video mixer, ảnh tĩnh, TTS RAM/cache, portrait, render snapshot/workflow và video workspace: **68 passed, 1 skipped**. `compileall` cũng PASS.

## Giới hạn / chưa xác minh
- Ảnh tĩnh đơn hiện chiếm toàn bộ khung hình trong suốt thời lượng narration; chưa có slideshow nhiều ảnh hoặc lịch đổi ảnh theo timecode. Bản xem thử Mixer Pro cũng nhận ảnh tĩnh.
- Chưa chạy trên Windows/Dell Vostro 5568, RAM 8 GB, GeForce 940MX thực tế; chưa benchmark RSS/latency/VRAM.
- Chưa chạy toàn bộ test suite. Kết quả kiểm thử có mục tiêu không phải chứng nhận hiệu năng phần cứng hoặc phát hành production.
