# RC938 – Multi-Hypothesis Conflict Gate
- Gom các giả thuyết có cùng khoảng timecode hiển thị; mỗi nội dung chuẩn hóa chỉ giữ điểm chứng cứ từng từ mạnh nhất, không tính số bản sao thành phiếu.
- Giữ ngưỡng RC937: chỉ thay thế giả thuyết đầu tiên khi điểm của nó <=0,65 và chỉ có một nội dung thay thế đạt >=0,90 với chênh lệch >=0,25. Nếu nhiều nội dung thay thế mạnh, giữ giả thuyết đầu tiên và báo tất cả xung đột quan sát được.
- Không thêm lượt ASR, không thay đổi timecode, không sửa phụ đề đã chấp nhận. Đây không phải đồng thuận nguồn âm học độc lập; không xác nhận nội dung nào đúng tuyệt đối.
- Kiểm thử trực tiếp RC936–938: 10 đạt. Hồi quy chọn lọc RC870–938 và RC99 (bao gồm các tên test rc99*): 451 đạt, 1 bỏ qua; xem reports/rc938_regression.log.
- Chưa đo WER/CER, ASR thật, toàn bộ suite, Windows/DPI, xử lý giọng chồng lấn hoặc đối chứng qua các lượt ASR độc lập. Không cần model mới. ZIP mã nguồn không kèm runtime/models.
