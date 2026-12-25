# RC7 – Removal Viewport Fix

- Tách QScrollArea của Biên tập video khỏi tab Xóa phụ đề gốc; không dùng scroll chung cho cả hai tab.
- Canvas giới hạn theo chiều rộng, tỷ lệ ảnh và chiều cao còn lại sau timeline, danh sách vùng. Khoảng dư ở cuối cột, không ở trong canvas.
- Thu gọn công cụ, đặt nhãn và combobox cùng hàng, thông báo dài rút gọn có tooltip đầy đủ.
- Giữ nguyên bốn chế độ xóa, thuật toán FFmpeg, đa vùng, dữ liệu và phụ thuộc.
- Cập nhật 6 kiểm thử tĩnh cũ phản ánh bố cục thay thế; thêm 3 kiểm thử tĩnh và mở rộng verify_workspace.py kiểm tra geometry ở 3 độ phân giải, 3 tỷ lệ ảnh, 2 chế độ.
- 22 kiểm thử trọng điểm đạt; compileall thành công. Bộ kiểm thử toàn bộ chưa được xác nhận sau thay đổi cuối: lần chạy toàn bộ trước đó hết thời gian; các lỗi assertion bố cục cũ đã được cập nhật và kiểm thử trọng điểm lại. Không có PySide6 trong môi trường thực hiện; kiểm thử Qt/Windows chưa chạy. Màn hình thấp hoặc DPI cao cần kiểm tra riêng.
