# RC662 – Unified Subtitle Repair Director (phạm vi triển khai)

- Lưu đề xuất timing chưa duyệt cùng thống kê và các nhãn cảnh báo, tệp JSON nguyên tử có checksum, giới hạn 1 MiB/tệp. Khóa snapshot kế thừa RC661 (nguồn, model, cấu hình, nội dung, timecode, khóa, bản đồ lời nói, liên kết nguyên ngữ).
- Khi bật tiếp tục, hàng đợi rảnh và snapshot hợp lệ, mở lại hộp duyệt mà không gọi transcribe_video. Tắt tiếp tục để nhận dạng mới. Cache không phải sự phê duyệt. Cache hỏng hoặc không hợp lệ quay lại đường nhận dạng bình thường.
- Kiểm tra trùng dòng, khóa, karaoke, giới hạn nguồn, chồng lấn toàn bộ đề xuất; kiểm tra lựa chọn lần nữa trước khi sửa. Từ chối khi bản đồ âm thanh thay đổi trong lúc duyệt. Khôi phục snapshot nếu lỗi ghi ô bảng.
- Trung tâm hoàn thiện thông báo có bao nhiêu đề xuất timing đã lưu trong chi tiết. Giữ nguyên các thao tác chọn tất cả/bỏ chọn và xác nhận người dùng. Không thêm model hoặc phụ thuộc.
- Kiểm thử chọn lọc: 103 đạt, 1 bỏ qua (PySide6). 4 test mới. Kiểm tra cú pháp các module sửa.
- Chưa có duyệt hỗn hợp timing và câu phục hồi trong một giao dịch; chưa điều phối tự động cả pipeline, chưa quản lý tổng dung lượng cache này, chưa nghiệm thu GUI Windows/DPI, model/video thật hoặc toàn bộ suite. Không khẳng định cải thiện WER/CER hoặc thời gian thực tế.
