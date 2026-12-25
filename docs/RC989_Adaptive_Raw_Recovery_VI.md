# RC989 – Adaptive raw recovery

Đối chứng PCM gốc: đánh giá tính khác biệt của view ngay khi vùng đích không đệm có thể vừa ngân sách. Nếu đã có kết quả đánh giá, không tính lại bộ lọc khi đối chứng; nếu phải cắt bớt đệm, đọc trực tiếp vùng được duyệt thay vì đọc toàn vùng rồi cắt. Giữ nguyên ngân sách, điều kiện chấp nhận, đường khôi phục checkpoint và ngưỡng nhận dạng. Thống kê raw_trimmed_pcm_bytes_avoided là byte đọc logic tránh được khi vùng cắt có chứng cứ khác biệt từ trước.

Đối chứng giả lập: vùng gốc 1,7 s, vùng duyệt 1,3 s, tránh đọc 12.800 byte PCM mono 16 kHz/16-bit, một lần recovery_view thay vì hai; kết quả câu 1000–1500 ms. Trường hợp view tương đương không gọi đối chứng, vẫn báo thiếu 500 ms. Không phải benchmark Faster-Whisper thật.

17 kiểm thử trực tiếp, 48 chọn lọc và 46 hồi quy cuối đạt (các nhóm trùng nhau). Bộ mở rộng trước đó bị ngắt, chưa có tổng kết. Chưa nghiệm thu WER, DER, Windows/Qt/DPI, tổng RAM hay toàn bộ suite. Không thêm model/phụ thuộc.
