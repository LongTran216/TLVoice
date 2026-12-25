# RC892 – Giao diện PA4 tinh gọn

- Nút thêm nguồn nằm cạnh tiêu đề từng danh sách; biểu tượng tệp dùng Qt native, không giải mã thumbnail.
- Preset dạng lưới 2 × 2, combobox nội bộ ẩn để giữ logic cấu hình cũ.
- Xuất MP4: một hàng hành động theo thứ tự kiểm tra, thử 20 giây, xem mẫu, mở MP4, xuất. Các bước kiểm tra/thử không bắt buộc.
- Dòng trạng thái độc lập với panel Xuất MP4.
- Mẫu xuất phải tồn tại và đúng revision để phát. Không dùng kết quả xuất chính thức thay cho mẫu.
- Không thay đổi engine AI, codec, hoặc ngân sách xử lý.

## Kiểm thử
156 kiểm thử nhóm chọn (7 mới), môi trường Linux không có PySide6. Kiểm thử mock/AST không thay thế nghiệm thu Qt thực tế. Chưa triển khai timeline/waveform, thumbnail thật, fullscreen hay chứng minh hiệu năng thực tế. Cần kiểm tra Windows 11 100/125/150/175% DPI, cửa sổ hẹp, panel ẩn/hiện và xuất mẫu thực tế.
