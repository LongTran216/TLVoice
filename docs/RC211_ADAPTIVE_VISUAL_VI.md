# RC211 – Adaptive Visual & Status Intelligence

- Model & môi trường: nút thu gọn cùng kiểu Nguồn video, mặc định đóng, lưu QSettings, safe-start luôn đóng. Lối tắt quản lý ASR, Sherpa thiếu model và ACE-Step tự mở khu vực.
- Trạng thái header có màu/ngữ nghĩa riêng: sẵn sàng, xử lý, chờ tài nguyên, hủy, tạm dừng RAM, đã dừng, hoàn thành, lỗi. QSS cục bộ không phụ thuộc bảng màu ứng dụng. Hoàn thành chỉ sau callback thành công.
- Hiệu ứng bề mặt Sapphire, Carbon, Halo, dùng gradient tĩnh, điều chỉnh cường độ theo tùy chọn hiện hữu; không thêm timer animation hoặc blur.
- Giữ ngưỡng RAM và chính sách checkpoint cũ; tự phục hồi RAM, điều phối liên tiến trình và nghiệm thu Windows vẫn tồn đọng.
- Kiểm thử chọn lọc 271 đạt (Linux, thiếu PySide6). Kiểm tra tương phản màu và cấu trúc luồng GUI bằng test, chưa nghiệm thu hình ảnh hoặc DPI thực tế. Không có benchmark tác động hiệu năng thực tế; không tuyên bố tăng tốc.
