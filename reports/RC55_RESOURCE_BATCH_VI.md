# RC55 — Theo dõi tài nguyên và tiếp tục batch

## Thay đổi

Trung tâm Tác vụ bổ sung dung lượng còn trống của hệ thống tệp dùng cho thư mục xuất. Thông tin được cập nhật theo chu kỳ cùng RAM và ngân sách CPU. Khi không đọc được thông tin đĩa, giao diện vẫn hiển thị RAM/CPU có sẵn.

Khi tiếp tục file batch, tác vụ đánh dấu hoàn tất được giữ nguyên nếu đầu ra còn tồn tại và có nội dung. Nếu đầu ra mất hoặc rỗng, video đó được đưa về hàng chờ. Trạng thái đang chạy từ lần trước cũng được thử lại. Trình xử lý sản xuất tiếp tục dùng checkpoint của từng bước.

## Nghiệm thu mục tiêu

- Tác vụ hoàn tất và file còn hợp lệ: bỏ qua khi tiếp tục.
- Tác vụ hoàn tất nhưng đầu ra mất/rỗng: chạy lại.
- Tác vụ gián đoạn: chạy lại bằng checkpoint.
- Chỉ số đĩa: phản ánh đúng filesystem thư mục xuất.

Windows 11, máy 16 GB RAM và gói Portable Offline cần chạy nghiệm thu trên máy đích. Bản này không tuyên bố tốc độ tăng nếu chưa đo trên cùng bộ media và cấu hình.
