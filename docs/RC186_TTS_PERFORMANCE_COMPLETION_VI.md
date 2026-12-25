# RC186 – Audiobook & TTS Performance Completion

## Triển khai
- Kiểm tra tín hiệu TTS theo đường `signal_only`: đọc theo khối 65.536 frame, chỉ tính số mẫu không hữu hạn và peak dBFS. Giữ ngưỡng -80 dBFS và điều kiện WAV cũ. Kiểm tra mẫu giọng chuyên sâu vẫn dùng đầy đủ chỉ số.
- Khóa `.synthesis.lock` trong thư mục checkpoint để ngăn hai writer cùng ghi progress/chunk/staging. Tác vụ trùng checkpoint báo bận, có thể chạy lại sau khi khóa được giải phóng. Không xóa file khóa.
- Cache nội dung opt-in: xác minh dấu vân tay nguồn trước và sau sao chép. Khi quota không đủ chỗ, chỉ thu hồi entry cùng khóa đã không hợp lệ, không xóa entry khác hoặc checkpoint. Không dùng hard link để tránh ảnh hưởng khi audio bị sửa. Giới hạn mặc định 1 GiB giữ nguyên.
- SHA-256 chương/tài liệu có kiểm tra hủy theo khối; không biến hủy thành cache miss.
- Đồng bộ tên phiên bản, EXE và ZIP Portable RC186.

## Nghiệm thu
158 test chọn lọc đạt trên Linux, 22,37 s. WAV tổng hợp 60 giây, mono 24 kHz PCM16, 5 lượt mỗi chế độ: trung vị 72,26 ms đầy đủ, 8,10 ms signal-only, hai chỉ số trùng nhau. Không đo tốc độ model TTS. Lần chạy đầu thiếu init_db (94 đạt, 1 lỗi), sau khởi tạo hồi quy đạt. Không chạy toàn bộ suite, không có nghiệm thu Windows/model thật/Portable. Khóa mới được test xung đột writer và resume trên Linux, chưa nghiệm thu Windows.

## Tồn đọng
- Adaptive Chunk Planning, Content Cache: tiếp tục opt-in; cần benchmark VieNeu thật. Chưa khử trùng lặp vật lý WAV hoặc tái sử dụng cache giữa audiobook và lồng tiếng. Chưa tối ưu native inference VieNeu, không đổi SDK.
- ASR Batch, Foreground OCR, Smart Hybrid, OCR gián đoạn RC182, phân vai Sherpa/gender ONNX, chất lượng lồng tiếng: cần kiểm chứng thực tế.
- Proxy VFR, GUI audiobook/video, nền phức tạp, Worker Isolation, Portable: chưa nghiệm thu đầy đủ.
- RC187 ưu tiên Preview/Proxy/Timeline, bảo toàn các hạng mục chưa nghiệm thu.
