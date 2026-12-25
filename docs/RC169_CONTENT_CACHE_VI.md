# RC169 – Adaptive Narration & Content Cache

## Sử dụng
Trong Sách & Tài liệu, bật Tách tiến trình audiobook, sau đó bật Tái sử dụng audio giống hệt giữa các tài liệu. Tùy chọn mới mặc định tắt. Chỉ kích hoạt khi nhận diện được hồ sơ model Turbo cục bộ; worker sử dụng chế độ HF offline. Nếu thiếu hồ sơ, tiếp tục checkpoint thông thường. Bỏ tick để tiếp tục checkpoint RC168.

Cache WAV trước khi điều chỉnh tốc độ/định dạng, khóa theo văn bản TTS chính xác, preset, SHA-256 mẫu giọng, cấu hình SDK và hồ sơ model. Hồ sơ gồm phiên bản SDK/ONNX Runtime, revision và metadata các asset HF; không phải phép băm toàn bộ trọng số thực sự được SDK nạp. Vì vậy vẫn là tùy chọn thử nghiệm, chưa nghiệm thu model thật. Không hỗ trợ đường tự sửa transcript.

Cache dùng chung ở projects/.narration-content-v1, tối đa 1 GiB WAV và 2048 mục. Không tự xóa cache hoặc checkpoint. Khi hết ngân sách, không lưu thêm. Khóa liên tiến trình và kiểm tra SHA-256 trước khi ghi WAV vào checkpoint. Yêu cầu tạo lại đoạn bỏ qua cache. Không hardlink, bản sao vẫn chiếm dung lượng đĩa; chưa đạt mục tiêu khử trùng lặp vật lý.

Báo cáo audiobook.json và progress.json có các bộ đếm content_cache_hits, content_cache_stored và content_cache_seconds. Đây là thống kê lần chạy, không phải tổng lịch sử. Cache có chi phí đọc/ghi và xác minh; chưa khẳng định tăng tốc trên model thật.

## Nghiệm thu
298 test chọn lọc RC130–RC169/pipeline đạt. TTS và hồ sơ model trong kiểm thử cache được mô phỏng, dùng WAV và đường ghép thực. Chưa nghiệm thu VieNeu, Whisper, GUI, Portable Windows, full suite. Không đổi mặc định Batch/Foreground.
