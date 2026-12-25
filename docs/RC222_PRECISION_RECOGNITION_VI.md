# RC222 – Precision Recognition Intelligence

- Căn chỉnh cục bộ và phát hiện offset/drift dùng chung một chỉ mục từ đã chuẩn hóa, sắp xếp theo thời gian.
- Lọc vị trí bắt đầu theo ký tự chuẩn hóa đầu tiên và cửa sổ thời gian; vẫn kiểm tra chuỗi từ liên tiếp, khoảng nghỉ, giới hạn thời gian và tính duy nhất. Dừng khi đã xác định có hai khoảng khớp khác nhau.
- So khớp từng token theo offset trong chuỗi đích, không tạo chuỗi nối trung gian. Kiểm tra hủy khi xây dựng và truy vấn chỉ mục.
- Giữ ngưỡng và quy tắc bảo vệ câu khóa/karaoke, không suy diễn timecode cho câu chưa có bằng chứng.
- Kiểm thử 1500 trường hợp đối chiếu ngẫu nhiên với thuật toán tham chiếu; 124 đạt, 1 bỏ qua trong nhóm hồi quy mở rộng.
- Chưa benchmark Whisper/Sherpa thật, chưa nghiệm thu Windows/GUI, chưa chạy toàn bộ suite. Phát hiện lời thoại bị bỏ sót và CTC không đổi; quota cache toàn hệ thống và phục hồi RAM ngoài lồng tiếng còn tồn đọng.
