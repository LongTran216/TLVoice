# RC600 – Adaptive TTS Cache Lifecycle (ứng viên mã nguồn)
- Cache audio dùng chung có thể tự thu hồi các cặp WAV/JSON hợp lệ theo lần sử dụng gần nhất khi đầy; không xóa tệp không nhận diện, checkpoint, đầu ra dự án hoặc cache đời cũ. Giữ giới hạn 1 GiB/2048 WAV, khóa liên tiến trình, sao chép có kiểm tra SHA-256. Nếu tệp không nhận diện chiếm quota, bỏ qua lưu mới. Chỉ áp dụng cho các tuyến cache đã đủ điều kiện.
- Adapter đặc trưng giọng RC598 tự chuyển về API ref_audio chuẩn khi gặp TypeError, ValueError, AttributeError hoặc NotImplementedError trong bước chuẩn bị; vô hiệu tuyến thử nghiệm trong phiên SDK đó. Không bỏ qua lỗi mẫu bị thay đổi hoặc lỗi tài nguyên.
- RUN_TTS_OFFLINE.bat thay thao tác nhập biến môi trường thủ công: khởi chạy offline có opt-in cache audio trong cây tiến trình; không sửa biến hệ thống. Cần tải đủ model trước. RUN.bat và uv run vnvoice giữ mặc định cũ. Không tự bật adapter RC598.
- 172 kiểm thử chọn lọc đạt (9,46 giây), gồm 5 test mới. Chưa có benchmark VieNeu thật, kiểm thử Windows GUI hoặc hồi quy toàn bộ. Chưa hoàn tất nghiệm thu để bật mặc định, phân đoạn thông minh, INT8 hoặc CPU autotune. Không thêm model hay thư viện.

## Sử dụng
- RUN.bat: ổn định, không tự bật thử nghiệm.
- RUN_TTS_OFFLINE.bat: offline toàn cây tiến trình, có thể ảnh hưởng tác vụ tải model Hugging Face; cache tự bỏ qua nếu không xác định được hồ sơ model.
- Không phải chứng nhận chất lượng âm thanh hoặc tăng tốc suy luận lần đầu.
