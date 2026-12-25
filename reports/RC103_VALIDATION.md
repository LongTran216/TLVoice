# RC103 Validation

## Phạm vi cập nhật
- Tối ưu bố cục tab Âm thanh và chuyển thành panel thu gọn bằng nút dài.
- Đưa Xuất file xuống cuối khu Biên tập video.
- Loại bỏ nút Biên tập/Xuất file ở khu điều hướng video.
- Bỏ nút Sửa câu ở thanh Timeline.
- Đổi tên và icon cho nút Dừng tác vụ / Nghe đầu ra.
- Bổ sung lựa chọn xuống dòng phụ đề linh hoạt hơn cho Preview và file xuất.

## Kiểm tra đã chạy
- `python -m py_compile src/vnvoice/main.py src/vnvoice/pro_timeline.py` ✅
- Không thêm dependency mới.

## Giới hạn
- Chưa chạy giao diện Qt thực tế do môi trường hiện tại không có PySide6 runtime để mở app.
- Chưa chạy bộ test hồi quy đầy đủ.
