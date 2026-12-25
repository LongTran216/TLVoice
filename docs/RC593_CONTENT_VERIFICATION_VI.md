# RC593 – Intelligent Content Verification (ứng viên mã nguồn)
- Kiểm chứng câu đã chọn dùng ngữ cảnh tối đa 350 ms mỗi đầu trong khoảng trống, chia sẻ khoảng trống giữa câu liền kề, kể cả câu không chọn. Không tăng số lượt suy luận. Chỉ lấy nội dung nằm trong timecode gốc; từ cắt biên, token thiếu, kết quả yếu hoặc chồng lấn bị từ chối. API cũ giữ hành vi khi không truyền context_bounds.
- Báo cáo số câu trùng nội dung và chưa đủ bằng chứng. Giữ nguyên timecode, giới hạn bảo vệ vai và karaoke. Không thêm model.
- 267 test chọn lọc đạt, 3 bỏ qua trước cập nhật metadata; chưa nghiệm thu GUI/Windows, model thật hoặc hồi quy toàn bộ. Chưa tích hợp CTC, sửa timecode khi kiểm chứng hoặc hợp nhất phân vai.

Ngưỡng logprob -1, no_speech 0,6 và ngữ cảnh 350 ms là lựa chọn bảo thủ chưa được benchmark âm thanh thật. Khi câu lệch ra ngoài mốc gốc, cần căn chỉnh trước; không mở rộng timecode bằng tác vụ này.
