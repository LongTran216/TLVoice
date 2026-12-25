# RC61 – nghiệm thu chọn lọc

Nguồn: RC60. Không thêm thư viện, đích Windows 11 / Python 3.11 / CPU / RAM 16 GB.

- Xóa hoạt ảnh nút, tab, điều hướng; giữ hover, focus và gradient tĩnh.
- Bốn theme mới, giữ theme cũ và tùy chỉnh. Nhãn trong cài đặt cho phép xuống dòng; phân loại sáng/tối từ màu nền thực tế.
- Điều phối tại ranh giới GUI/API: Eco giải phóng VieNeu nếu đã nạp; Balanced/Performance chỉ khi RAM khả dụng dưới 4 GiB. Không có số liệu RAM thì giữ model ở hai chế độ sau. Không chờ khóa bận. Không ép dừng engine. Không cam kết RSS giảm ngay do allocator.
- Không triển khai cache đa model, luồng CPU thay đổi giữa inference, hay scheduler dựa trên dự đoán. Không thay đổi cơ chế batch nội bộ hoặc chất lượng AI. Chưa tái cấu trúc toàn bộ UI.
- Kiểm thử Linux Python 3.13.5: 197 đạt, 1 bỏ qua (PySide6 thiếu). Không đo RAM/tốc độ inference trên model thật, không xác nhận DPI/Windows. Chưa nghiệm thu Portable Offline.
- Test cũ về bật/tắt motion được thay bằng kiểm tra bỏ qua thiết lập cũ, theo yêu cầu loại bỏ tính năng.
