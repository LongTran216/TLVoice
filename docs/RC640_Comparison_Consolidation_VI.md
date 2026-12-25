# RC640 – TTS Comparison Consolidation

- Bộ nhớ LRU nội bộ mỗi lần kiểm chứng: tối đa 128 cặp văn bản gốc/transcript giống hệt, tối đa 8192 ký tự tổng mỗi cặp. Báo cáo từng đoạn có bản sao độc lập, vẫn xác thực audio riêng.
- `comparison_reuses` ghi số lượt tái sử dụng. Không thêm cache ổ đĩa, model hoặc tùy chọn.
- Bỏ tính CER khi chuỗi chuẩn hóa trùng hoàn toàn; tránh tính lại profile lặp khi đầu vào giống nhau.
- Rút gọn tiền tố/hậu tố giống nhau trước khi tính profile Levenshtein. Giữ chính sách tối thiểu indel trong các đường đồng hạng; giới hạn 250000 ô áp dụng phần còn lại. Có thể đánh giá thêm lỗi cục bộ ở đoạn dài trước đây bị bỏ qua.
- Đối chứng 3969 cặp chuỗi nhị phân dài 0–5 ký tự với oracle độc lập. Lô 11 đoạn (10 cặp giống hệt, 1 văn bản khác) chỉ phân tích hai lần, ASR giả lập một lần. Không phải benchmark model thật.
- Chưa thay đổi điều phối TTS–ASR, chưa nghiệm thu INT8/cache thử nghiệm, chưa kiểm thử VieNeu/Whisper thật hoặc GUI Windows.
