# RC952 – Unified Subtitle Repair & Quality Controller

- Gộp duyệt nội dung thay thế vào cửa sổ duyệt hỗn hợp. Không tự chấp nhận nội dung thay thế. Chỉ lựa chọn thay thế cho câu bổ sung được chọn, có đúng nội dung và mốc thời gian, không karaoke.
- Lưu nội dung thay thế cùng ReviewRow trong checkpoint; checkpoint RC951 thiếu trường này được đọc với mặc định rỗng. Không tự áp dụng khi khôi phục.
- Kiểm chứng cả lựa chọn thay thế trong kế hoạch giao dịch trước khi áp dụng, giữ khóa vai, kiểm tra snapshot và cơ chế hoàn tác hiện có.
- Không thay đổi ASR, ngân sách, model hay runtime. Không mở rộng tự sửa nội dung đã chấp nhận.
- Kiểm thử trực tiếp: 26 đạt trong 1,43 giây (7 trường hợp mới). Hồi quy mở rộng hết hạn trước báo cáo cuối, không xác nhận toàn bộ đạt. Kiểm thử Linux Python 3.13.5; thiếu PySide6 nên chưa nghiệm thu Qt, Windows/Python 3.11, DPI hoặc benchmark ASR thật.
- Phiên bản ứng viên kiểm thử, chưa phải production hoàn chỉnh.
