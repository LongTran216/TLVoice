# RC571 – Resource Boundary Consolidation

Nền RC570. Không thêm model hay thư viện.

- GUI: bắt đầu ghi nhận delta sau admission; tác vụ bị chặn không nhận delta từ tác vụ khác. Các bộ đếm vẫn là cấp tiến trình, không phải đo độc quyền từng worker.
- Whisper/RapidOCR: thu hồi bắt buộc không cần lấy mẫu RAM trước khi release.
- Forecast: chỉ thu hồi cache có model và TTS đang nạp; trả False nếu không thu hồi, tránh lập lại resource plan vô ích. Không thay đổi ngưỡng TTL hay suy luận.
- Test RC199: cập nhật kỳ vọng schema 4 thành 5, vốn đã được dùng trong RC570; giữ các kiểm tra tính toàn vẹn.

Kiểm thử chọn lọc xem reports/RC571_TESTS.txt. Hồi quy toàn bộ bị dừng ở khoảng 12%; chưa xác nhận GUI/DPI, RAM, suy luận model trên Windows, hay tăng tốc toàn tác vụ. Phạm vi hợp nhất kiến trúc sâu chưa hoàn thành.
