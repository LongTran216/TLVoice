# RC951 – Unified Subtitle Review

- Luồng phục hồi thông thường dùng một cửa sổ duyệt thay vì hai khi có đề xuất thay nội dung. Cột tùy chọn thay thế mặc định bỏ chọn; chọn toàn bộ câu không tự chọn nội dung thay thế.
- Chỉ áp dụng nội dung thay thế khi câu cũng được chọn bổ sung và đề xuất vẫn khớp chính xác nội dung/timecode. Bảo toàn metadata, không sửa câu karaoke, không sửa phụ đề đã chấp nhận.
- Giữ xác minh trạng thái nguồn và giao dịch bổ sung/hoàn tác hiện có. Luồng duyệt hỗn hợp giữ nguyên hai bước để tránh thay đổi giao dịch.
- Không thêm model, không thay đổi ASR hoặc ngân sách.
- 468 bài hồi quy chọn lọc đạt (31,62 giây theo báo cáo pytest; tiến trình công cụ hết hạn sau khi báo cáo đã hoàn thành). 5 bài trực tiếp đạt. Cú pháp các module sửa đã kiểm tra. Chưa có PySide6 để nghiệm thu GUI, chưa nghiệm thu Windows/Python 3.11/DPI, toàn suite hoặc benchmark ASR thật.
