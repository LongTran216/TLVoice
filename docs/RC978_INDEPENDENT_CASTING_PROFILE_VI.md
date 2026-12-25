# RC978 – Kiểm chứng hồ sơ giọng độc lập

- Khi lập hồ sơ giọng, thu SHA-256 của vùng PCM đã giải mã, kể cả khi kết quả classifier lấy từ cache. Chỉ tính một phiếu mạnh cho mỗi nội dung PCM trong cùng nhóm; loại phiếu xác nhận dùng chung giữa các nhóm. Không bỏ qua nhãn cảnh báo trái ngược.
- Đồng bộ quy tắc veto nhãn trái ngược của reconcile_groups với bước lập hồ sơ: chứng cứ VAD không đủ không được xác nhận nhãn, nhưng vẫn cảnh báo mâu thuẫn nếu đánh giá nhóm hợp lệ.
- Không đổi model, ngưỡng, timecode, chế độ tách nhóm thử nghiệm. API giả lập cũ không cung cấp danh tính PCM vẫn dùng đường tương thích; classifier nội bộ cung cấp danh tính khi được yêu cầu.
- 60 kiểm thử chọn lọc đạt, gồm 6 kiểm thử RC978. FFmpeg thật trên WAV tổng hợp, classifier/VAD giả lập. Bộ hồi quy mở rộng chưa hoàn tất; chưa kiểm chứng DER, độ chính xác Nam/Nữ, CPU/RAM, Windows 11/Qt/DPI hoặc toàn bộ suite. Không giảm số lượt suy luận; có thêm chi phí hash.
