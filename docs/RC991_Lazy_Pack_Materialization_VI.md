# RC991 – Lazy packed ASR materialization

Hash từng phần Float32 theo đúng thứ tự byte của cụm ghép, gồm khoảng lặng. Chỉ concatenate khi cần gọi ASR mới. Giữ nguyên khóa cache, cấu hình, ngân sách, ánh xạ timecode và cổng chấp nhận. Kiểm tra hủy giữa các phần hash. Thống kê pack_concat_avoided và pack_concat_bytes_avoided chỉ đo cấp phát mảng ghép tránh được, không đo RAM RSS.

Kiểm thử PCM tổng hợp: cụm 24,6 giây cache trúng tránh cấp phát 1.574.400 byte; cụm 2,6 giây phải chia vì ngân sách tránh 166.400 byte. Đầu vào ASR còn lại giống từng phần tử. 21 kiểm thử trực tiếp và 157 hồi quy chọn lọc đạt (có trùng). Chưa benchmark model thật, WER, DER, Windows, Qt, DPI, toàn suite. Không thêm phụ thuộc hay model. Không tuyên bố giảm số lượt ASR so với RC990; đây là giảm sao chép dữ liệu trên đường cache và budget split.
