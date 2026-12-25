# RC887 – Gia hạn ngân sách phục hồi

- Khi ngân sách phiên cũ hết, cấp phiên mới (tối đa hai lượt, 45 giây đích mỗi lượt), bảo toàn lịch sử vùng đã thử hoàn tất trong checkpoint đã duyệt.
- Vùng chưa hoàn tất không được chuyển vào lịch sử; tiếp tục có thể xét lại.
- Checkpoint RC887 có lịch sử trước phiên hiện tại, tối đa 2.400 khoảng hợp lệ, không chồng lấn; vượt giới hạn không lưu checkpoint mới. Tương thích đọc RC886.
- Chỉ tái sử dụng theo khóa snapshot nguồn, phụ đề, bản đồ âm thanh và cấu hình hiện hành.
- Khi toàn bộ vùng hiện hành đã được thử, hỏi người dùng trước khi thử lại. Thử lại theo yêu cầu đặt lại lịch sử đã duyệt và bằng chứng empty/stop liên quan.
- Không coi vùng đã thử là khoảng lặng hoặc phụ đề chính xác. Không tự áp dụng thay đổi văn bản.
- Ví dụ mô phỏng 3 vùng rời nhau: hai vùng đã hoàn tất ở phiên cũ, phiên mới chỉ lên lịch vùng thứ ba.
- 289 kiểm thử chọn lọc đạt, gồm 7 mới. Chưa benchmark model thực tế, chưa nghiệm thu Windows/Qt; không có model mới. Lịch sử chỉ lưu sau thay đổi được duyệt như RC886; không lưu đề xuất chưa duyệt. Chưa chuyển chiến lược ASR tự động.
