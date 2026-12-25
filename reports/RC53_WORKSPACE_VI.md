# VNVoice Studio 18.0 RC53 — Timeline và hướng dẫn sử dụng

Mở **Tác vụ → Hướng dẫn sử dụng** để tra 11 chủ đề ngay trong ứng dụng. Có thể nhập từ khóa tiếng Việt có dấu hoặc không dấu rồi chọn chủ đề trong danh sách.

Trong **Video & Lồng tiếng → Biên tập video**, chọn một câu và kéo khối phụ đề trên timeline để xem mốc mới cùng khung hình. Kéo mép để chỉnh độ dài, thả chuột để ghi, nhấn Esc để bỏ lượt kéo. Ở màn hình xóa phụ đề nhiều vùng, thu gọn **Lịch vùng xử lý** để dành diện tích cho preview.

## Nghiệm thu

- Toàn bộ 1.007 ca pytest đạt trên Linux. Qt offscreen 6.8.3 đạt 147 phép kiểm tra ở mỗi mức 100%, 125%, 150% và 200% trên màn hình ảo 3840×2160.
- Kiểm tra bằng sự kiện chuột và bàn phím xác nhận kéo thân, kéo mép, cập nhật preview, hủy bằng Esc và ghi đúng một lượt sửa. Khi chọn từ bảng, khối được chọn trên timeline cập nhật theo.
- Kiểm tra cửa sổ chính xác nhận hoàn tác, làm lại, mở lại dữ liệu phiên và xuất SRT giữ đúng timecode. Phóng to, vừa khung và mở/đóng toàn màn hình đã chạy trên Qt Linux.
- Kiểm tra hướng dẫn xác nhận mở từ tab thứ ba trong Tác vụ, tìm không dấu, kết quả rỗng và xóa bộ lọc.
- Trên màn hình ảo 800×800 ở 200%, vùng xem nhiều vùng đạt kiểm tra nhưng phần thiết lập ASR nâng cao vẫn cần cuộn ngang. Chưa nghiệm thu phát video, DPI và độ trễ tương tác trên phần cứng Windows 11.
