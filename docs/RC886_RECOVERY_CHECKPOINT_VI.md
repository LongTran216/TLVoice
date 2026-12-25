# RC886 – Toàn vẹn checkpoint phục hồi

- `attempted` là vùng đã lên lịch trong phiên, không phải bằng chứng âm học. `confirmed_attempted` chỉ ghi khi worker trả `recovery_attempt_complete is True`.
- Checkpoint `reviewed_rc886` chỉ lưu vùng đã xác nhận; checkpoint reviewed cũ không được dùng vì không phân biệt hai trạng thái. Không xóa checkpoint cũ, không thay đổi phụ đề.
- Nếu còn ngân sách, phiên tự động xét vùng chưa lên lịch; nếu hết vùng nhưng có lượt chưa hoàn tất, báo incomplete. Ngân sách vẫn tối đa hai lượt, 45 giây đích mỗi lượt.
- Khi người dùng khởi động lại và checkpoint hết ngân sách, tạo phiên mới; các bằng chứng empty/stop độc lập vẫn được kiểm tra như trước. Phiên mới có thể thử lại vùng đã xác nhận, không có bảo đảm loại trừ mọi suy luận lặp xuyên phiên.
- Không tự áp dụng nội dung, không thêm model hoặc thay đổi thông số ASR.
- 209 kiểm thử nhóm chọn đạt trên Linux, gồm 5 kiểm thử mới. Chưa thử model thật hoặc Qt Windows 11.
