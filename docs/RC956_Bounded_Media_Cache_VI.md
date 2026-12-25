# RC956 – Bounded Media Cache & Timestamp Integrity

- Bốn cache tổng hợp waveform/thumbnail có giới hạn 8 MiB payload ước tính mỗi cache, đồng thời giữ giới hạn số mục hiện có. Đây không phải giới hạn RSS; không gồm khóa, bộ nhớ tạm, cache từng frame, Qt hoặc tiến trình FFmpeg. Có thể tính lặp dữ liệu dùng chung, ưu tiên giới hạn bảo thủ.
- Cache RAM bị xóa trong khi tác vụ đang chạy không bị kết quả cũ nạp lại. Không hủy tác vụ đang chạy và không xóa cache đĩa.
- Các slot có timestamp làm tròn trùng nhau dùng chung lượt lấy frame; vẫn trả đúng số slot và timestamp. Frame thất bại không được lưu qua các yêu cầu. Cache đĩa của pipeline sản xuất kiểm tra chính xác danh sách timestamp theo yêu cầu, kể cả timestamp lặp.
- 87 kiểm thử chọn lọc đạt (reports/rc956_media_regression.log). Có giải mã FFmpeg trên video sinh tổng hợp, không có benchmark độ trễ trên video thực tế. Chưa kiểm thử toàn suite, Qt/Windows/DPI/ASR. Không bổ sung model/thư viện.
