# RC953 – Transaction Evidence & Regression Consolidation

- Kiểm tra lại dữ liệu hiển thị của mọi đề xuất đã chọn trước giao dịch: nội dung cũ/mới, timecode và dòng mục tiêu. Từ chối dữ liệu lỗi thời hoặc không khớp. Không sửa dữ liệu nếu kiểm tra thất bại.
- Từ chối timecode không phải số nguyên (kể cả bool) và nội dung sửa chứa mã karaoke. Từ chối lựa chọn không hợp lệ trước khi tạo tập hợp.
- Giữ quy trình duyệt, checkpoint, rollback và hoàn tác hiện có; không bổ sung model hay lượt ASR.
- 10 ca kiểm thử mới. 485 ca hồi quy chọn lọc RC870–953 và RC99 hoàn tất theo nhóm. 42 ca trực tiếp (có 17 ca trùng bộ hồi quy); tổng 510 ca riêng biệt.
- Xem reports/rc953_regression.log. Không phải toàn bộ suite. Không có PySide6; chưa nghiệm thu Qt, Windows 11, Python 3.11, DPI hay ASR thực tế. Không xác nhận Production hoàn chỉnh. ZIP mã nguồn, không chứa runtime/model offline.
