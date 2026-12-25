# RC594 – Intelligent Subtitle Repair (ứng viên mã nguồn)
- Kiểm tra & báo cáo bổ sung sửa cấu trúc theo lô: chồng lấn ≤150 ms và vượt cuối video ≤250 ms, giữ ít nhất 500 ms. Không đổi nội dung, thứ tự, thời điểm bắt đầu, trường phân vai; bảo vệ câu khóa/karaoke.
- Duyệt mức chồng lấn và số cảnh báo trước/sau; kiểm tra lại nguồn, bảng, khóa, thời lượng và liên kết nguyên ngữ. Cập nhật theo lô, vô hiệu cache, xác minh kết quả và khôi phục ô nếu ghi lỗi. Hoàn tác trong giới hạn lịch sử hiện có.
- 277 kiểm thử chọn lọc đạt, 2 bỏ qua. Chưa nghiệm thu GUI thật, Windows/DPI, model hoặc hồi quy toàn hệ thống. Không thêm model. Chưa hợp nhất kiểm chứng âm học, CTC hay phân vai.

Mở Biên tập → Kiểm tra & báo cáo… → Sửa lỗi cấu trúc (N). Kiểm tra dự báo trước khi xác nhận. Timecode → Sửa chồng lấn nhỏ… giữ phạm vi cũ. Không tự xóa câu trùng, sửa văn bản, suy đoán vùng thiếu. Rút ngắn thời lượng có thể tăng tốc độ đọc. Giảm chồng lấn không chứng minh khớp âm thanh.
