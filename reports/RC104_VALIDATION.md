# RC104 Validation

## Nội dung nâng cấp
- Chuyển cụm **Âm thanh** xuống dưới khu **Biên tập video / Xuất file**.
- Giảm kích thước tab **Nội dung / Phụ đề** trong Inspector.
- Đổi icon cho **Dừng tác vụ** và **Nghe đầu ra**.
- Cân bằng hai nút **Xử lý tự động** và **Xuất video**.
- Bổ sung **Tùy chọn xử lý tự động…** để lưu cấu hình chạy từ đầu tới cuối.
- Cải thiện thuật toán căn dòng phụ đề: thêm số dòng tối đa và ưu tiên ngắt ở dấu câu.

## Kiểm tra đã chạy
- `python -m py_compile src/vnvoice/main.py` ✅

## Ghi chú
- Không thêm dependency mới.
- Chưa chạy Qt GUI trực tiếp trong môi trường hiện tại.
