# RC618 – Kiểm tra khoảng nghỉ

Khi bật kiểm tra chất lượng đoạn đọc, dùng cùng lượt đọc PCM để đo khoảng gần im lặng đầu, cuối và giữa đoạn. Cửa sổ 50 ms, ngưỡng peak 0.001 (-60 dBFS), đánh dấu từ 1.5 giây. Khoảng nghỉ hợp lệ cũng có thể bị đánh dấu; không tự cắt, sửa hoặc kết luận thiếu chữ. Chế độ ASR chọn lọc kiểm chứng thêm các đoạn bị đánh dấu, trừ tín hiệu không sử dụng được. Giữ nguyên chế độ kiểm tra cache, Lồng tiếng, FP32 và các tính năng thử nghiệm.

Kiểm thử tổng hợp WAV nhân tạo, chưa đo chất lượng VieNeu/Whisper thật, Windows GUI hoặc hồi quy toàn hệ thống. Có thể tăng chi phí kiểm chứng nếu nhiều khoảng nghỉ tự nhiên. Không cần model mới.
