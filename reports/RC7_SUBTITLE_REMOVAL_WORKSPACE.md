# RC7 – Subtitle Removal Workspace

- Giữ 4 chế độ: tự động theo luồng, phụ đề mềm, vùng cố định, nhiều vùng theo thời gian. Temporal/adaptive không còn trong UI; API cũ giữ tương thích.
- Auto chỉ phân tích stream, không phát hiện chữ cứng. Nếu có cả hai loại, dùng vùng cố định/nhiều vùng để loại stream mềm và xử lý hình ảnh.
- Danh sách vùng thao tác trực quan, thêm/cập nhật/xóa, mốc thời gian từ timeline hoặc toàn video. Tối đa 32 vùng; vùng khác đang hoạt động hiển thị xanh, vùng chỉnh sửa vàng. Vùng được lưu trong phiên làm việc, không tự tracking.
- Giới hạn vùng cách biên một pixel. Preview theo kích thước splitter, timeline một hàng, inspector căn trên. Spinbox giảm padding và đặt chiều cao tối thiểu cho âm lượng.
- Preview seek dùng pool riêng một worker, bỏ request đang chờ đã lỗi thời, cache giới hạn 12 ảnh/24 MiB (một ảnh lớn vẫn được giữ).
- Không thêm model, OCR, OpenCV hay dependency. FFmpeg delogo không phục hồi nền thật; vùng lớn/nền phức tạp có thể mờ.
- Giữ metadata 18.0.5rc2 và toàn bộ backlog. Kiểm thử Linux, chưa kiểm chứng Windows/PySide6/DPI, chưa có video thực tế từ người dùng để đánh giá chất lượng.
- 487 passed, 1 skipped trước thay đổi cuối về cache/seek; xem kết quả kiểm thử cuối nếu có trong báo cáo.
