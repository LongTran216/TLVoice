# VNVoice RC1094 — Interactive Slideshow Timeline & Visual Quality Control

## Phạm vi
- Tiếp nối trực tiếp RC1093, giữ cấu trúc dự án và các luồng TTS/video hiện có.
- Chuyển Timeline slideshow từ hộp thoại chỉ đọc thành trình biên tập có thể sửa thời lượng và thứ tự cảnh.
- Bổ sung kiểm tra ảnh trùng byte bằng SHA-256 và thống kê cảnh có tỷ lệ khung hình khác biệt.
- Giữ nguyên Adaptive TTS policy của RC1093; không tuyên bố tăng tốc/chất lượng khi chưa có benchmark so sánh.

## Thay đổi kỹ thuật
- `src/vnvoice/long_video_workspace.py`: dialog biên tập timeline, thay đổi thời lượng, di chuyển cảnh, cảnh báo lệch audio, lưu manifest qua file tạm và kiểm tra lại trước khi thay thế.
- `src/vnvoice/slideshow_engine.py`: `analyze_slideshow_visuals()` trả về cảnh, tổng thời lượng, cảnh lệch tỷ lệ và nhóm ảnh trùng byte.
- `tests/test_rc1093_slideshow_manifest_integrity.py`: bổ sung kiểm thử phát hiện ảnh trùng và không trùng.
- Version: `18.0.271rc1094`.

## Kiểm thử đã chạy
- `python -m compileall -q src/vnvoice`: PASS.
- `python -m pytest -q tests/test_rc1093_slideshow_manifest_integrity.py tests/test_rc765_long_video_composer.py`: 26 PASS.
- ZIP integrity: cần chạy `unzip -t` trên gói phát hành.

## Giới hạn chưa xác minh
- Không có PySide6 trong môi trường đóng gói hiện tại; không thể import/chạy GUI Qt và không thể xác minh tương tác dialog trên Windows.
- Toàn bộ pytest chưa đạt cổng nghiệm thu: `tests/test_rc588_preview_startup.py` lỗi collection (`StopIteration`, không tìm thấy class `VideoOverlayView`). Khi bỏ qua file này, suite tiếp tục chạy nhưng quá thời gian môi trường và xuất hiện một failure chưa thu được traceback đầy đủ.
- Chưa chạy trên Windows 11 / Python 3.11, chưa chạy FFmpeg render thực tế, chưa benchmark TTS trên RAM 8 GB / GeForce 940MX.
- Phát hiện trùng hiện chỉ là trùng byte; chưa có perceptual hash, phát hiện ảnh gần giống hoặc ảnh trắng.

## Cách xác minh trên Windows
1. Giải nén ZIP vào thư mục mới.
2. Dùng Python 3.11 và môi trường uv của dự án.
3. Chạy `VERIFY_RC1094.bat`.
4. Mở VNVoice, vào Ghép video & audio, chọn manifest slideshow JSON và nhấn Timeline.
5. Thử sửa thời lượng, di chuyển cảnh, lưu; kiểm tra file JSON và preview.
6. Thử timeline lệch narration để xác nhận cảnh báo; thử file ảnh bị thiếu để xác nhận chặn lưu/xuất.
