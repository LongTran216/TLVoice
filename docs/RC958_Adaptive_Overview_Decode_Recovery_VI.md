# RC958 – Phục hồi giải mã thumbnail tổng quan

Dùng chung cache frame 128 mục / 8 MiB của RC957 cho thumbnail tổng quan và chi tiết. Khóa bao gồm kích thước, timestamp, nguồn và stamp. Giữ nguyên tham số FFmpeg của từng loại; không dùng ảnh kích thước khác để thay thế. Sau lỗi tạm thời, chỉ giải mã lại frame chưa thành công. Không tăng ngân sách cache. Khi nguồn thay đổi trong khi tạo kết quả tổng hợp, trả danh sách rỗng thay vì trả kết quả trộn phiên bản.

Kiểm thử FFmpeg với video tổng hợp 3 giây: 8 yêu cầu ban đầu (1 lỗi giả lập), lần thứ hai chỉ cần 1 lần giải mã; 9 lượt gọi thay vì 16 theo hành vi cũ. 8 lượt giải mã thành công, 1 lỗi giả lập không khởi chạy FFmpeg. 7 ảnh được dùng lại, đúng từng byte. Kiểm thử cũ được cập nhật kỳ vọng số lượt gọi từ 16 thành 9. 76 kiểm thử media chọn lọc đạt (reports/rc958_media_regression.log).

Giới hạn: chưa giải mã hàng loạt nhiều timestamp trong một tiến trình; cache dùng chung có thể tăng cạnh tranh LRU. Chưa đo tốc độ toàn ứng dụng, RAM thực tế, Qt, Windows 11 hoặc toàn bộ suite. Không cần model mới.
