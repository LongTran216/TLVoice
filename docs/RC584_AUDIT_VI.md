RC584 – Preview Geometry & Recovery Reliability (ứng viên mã nguồn)
- Bỏ cập nhật scene khi tỷ lệ video không đổi; từ chối kích thước không hữu hạn hoặc không dương.
- Preview nhúng vẫn giới hạn chiều cao nếu cửa sổ chính fullscreen; chỉ fullscreen của video bỏ giới hạn.
- Fit sau khi cập nhật giới hạn chiều cao; giải phóng dialog fullscreen sau khi trả widget về layout.
- Kiểm tra hủy đối chứng ngay sau khi vào lease suy luận, trước khi đọc PCM/nạp model.
- 163 kiểm thử chọn lọc đạt (bao gồm 12 trường hợp mới); 1183 tệp Python phân tích cú pháp thành công.
- Không có PySide6, chưa nghiệm thu GUI/DPI Windows, model thật, hồi quy toàn bộ. Không đổi thuật toán nhận dạng chính, không có benchmark toàn tác vụ.

Checklist Windows: mở video ngang 16:9, dọc 9:16, vuông và ultrawide; đổi nguồn cùng tỷ lệ, fullscreen/thoát 20 lần; kiểm tra thanh điều khiển bán trong suốt, kéo seek, CC, Esc và DPI 100/125/150/200%. Kiểm tra hủy đối chứng khi chờ quyền suy luận.
