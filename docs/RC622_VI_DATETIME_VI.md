# RC622 — Cách đọc ngày giờ tiếng Việt

- Chỉ hoạt động với tùy chọn pronunciation hiện có trong đọc tài liệu/audiobook. Không bật mới mặc định, không thay đổi đường lồng tiếng hoặc Tạo giọng thông thường.
- `ngày 29/02/2024` → `ngày 29 tháng 2 năm 2024`; `lúc 08:05` → `lúc 8 giờ 5 phút`. Kiểm tra lịch Gregorian và giờ 24h. Giữ số dưới dạng chữ số để SDK tiếp tục chuẩn hóa.
- Giữ nguyên ngày giờ không có từ dẫn, sai định dạng/không hợp lệ, có hậu tố múi giờ hoặc khoảng giá trị nhận diện được. Không phải bộ phân tích ngữ nghĩa tổng quát; không cam kết phát hiện mọi ngữ cảnh kỹ thuật.
- Chính sách checkpoint pronunciation được đổi riêng; bản không bật pronunciation giữ định danh cũ. Checkpoint cũ có pronunciation có thể cần tạo lại, không tự xóa. Xem trước, audiobook và checkpoint dùng cùng chính sách.
- 28 ca kiểm thử mới, bao gồm đối chứng text thực tế truyền tới engine giả lập và resume audiobook. Hồi quy chọn lọc: xem reports/rc622_selected_tests.log.
- Chưa kiểm thử nghe với VieNeu thật, Whisper thật, GUI Windows 11 hoặc toàn bộ bộ kiểm thử. Không khẳng định tăng tốc suy luận hay chất lượng phát âm thực tế. Các thử nghiệm INT8/cache cũ giữ nguyên.
