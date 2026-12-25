# RC576 – Smart Contextual Inspector

## Phạm vi
- Giữ nguyên toàn bộ thuộc tính nội dung, timecode, vị trí và kiểu chữ.
- Đổi tên tab Phụ đề thành Kiểu chữ để phân biệt với Nội dung; đổi Vị trí chữ thành Vị trí phụ đề.
- Không ghi lại nội dung, timecode, tọa độ và nguyên ngữ nếu giá trị không đổi. Khi nạp nội dung/tọa độ mới, chặn tín hiệu tạm thời và khôi phục trạng thái trước đó bằng finally. Giữ lượt refresh cuối; seek vẫn hoạt động theo cơ chế hiện hành.
- Không thay đổi thuật toán nhận dạng hay cấu hình model.

## Kiểm thử
56 test đầu tiên đạt. Lượt mở rộng đầu 736 đạt, 2 lỗi kiểm tra tên tab cũ, 2 bỏ qua. Đồng bộ ba kiểm thử tĩnh về nhãn mới; lượt mở rộng cuối 742 đạt, 2 bỏ qua. Bốn test mới dùng mô phỏng đối tượng GUI. Không xóa kiểm thử.

## Giới hạn
Chưa chạy hồi quy toàn hệ thống; chưa kiểm thử GUI Windows, DPI, model thật hoặc FPS. Không khẳng định tăng tốc toàn bộ phần mềm. Thay đổi không bảo vệ bản nháp chưa áp dụng khi chuyển câu; hành vi này giữ nguyên.
