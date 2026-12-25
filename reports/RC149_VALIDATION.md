# RC149 – Kiểm thử và tồn đọng

## Phạm vi đã triển khai
- Tích hợp thực tế `pipeline_recovery.recover_selectively` vào `subtitle_ai.transcribe_video` cho adaptive/balanced + recall_auto + gap_recovery. Bỏ chuỗi retry riêng + coverage mở rộng trong đường này; đường chuyên sâu không đổi.
- Chọn vùng có VAD chưa phủ và câu suspicious; một lượt retry câu, tối đa hai lượt cho vùng thiếu có ứng viên hợp lệ. Dừng sớm với kết quả trống; không xóa câu cũ. Bảo vệ timecode và không chèn chồng câu. Lưu vùng không có bằng chứng VAD và vùng chưa xác nhận.
- Giới hạn số lượt Whisper bổ sung, tổng thời lượng đầu vào, thời gian suy luận bổ sung; kiểm tra trước khi chạy lượt mới. Không giới hạn ASR chính, cache hit không tiêu ngân sách. Giữ nguyên cơ chế hủy ở ranh giới xử lý.
- Không tạo full-source PCM lọc/stereo trong đường chọn lọc; xử lý cục bộ. Chỉ chạy Sherpa đối chứng tự động khi chọn engine cụ thể trong đường chọn lọc. CTC vẫn theo tùy chọn hiện tại.
- Thêm telemetry thời gian theo giai đoạn; cập nhật tên, tooltip và trạng thái GUI. Không tự chạy bước phục hồi Hybrid đa engine trong GUI Thông minh/Cân bằng.

## Kết quả kiểm thử trong môi trường Linux
219 test hồi quy chọn lọc đạt, trong đó 11 test RC149. Xem RC149_TEST_RESULTS.txt. Kiểm thử mock so sánh 30 giây/15 câu với các khoảng không có VAD nhưng PCM không bằng 0: đường audit cũ có 45 lượt Whisper giả lập (gốc/giảm nhiễu/bandpass), đường mới 0, giữ cùng hàng phụ đề. Không phải benchmark end-to-end hay chứng minh CER. Test 180 giây/60 vùng nghi vấn xác nhận 12 lượt bổ sung tối đa, 48 vùng chưa chạy được báo cáo; 12 vùng rỗng được giữ nghi vấn. Test riêng giới hạn thời gian, tổng mẫu, cache resume và tích hợp đường gọi thật với model mô phỏng. Bộ test có kiểm tra FFmpeg trên tín hiệu/video tổng hợp từ phiên bản trước.

## Tồn đọng và giới hạn
- Chưa chạy toàn bộ bộ test, model Whisper/Sherpa/CTC thật, GUI Windows 11, benchmark video 3 phút của người dùng. Chưa có bằng chứng tốc độ/CER/timecode thực tế cải thiện; bỏ kiểm chứng ngoài VAD và kiểm tra thiếu từ trong câu có thể giảm recall so với chuyên sâu. Không tuyên bố chất lượng tương đương.
- Ngân sách Whisper mới chỉ áp dụng đường chọn lọc có recall_auto; đường nhận dạng off dùng retry/recovery RC148, chế độ chuyên sâu giữ chi phí cũ. Sherpa/CTC còn ngân sách riêng, Hybrid API có thể yêu cầu phục hồi riêng, chưa có ngân sách wall time toàn engine. Giới hạn thời gian không ngắt inference đang chạy.
- OCR vẫn lưới 12 FPS cho Hybrid Thông minh, chưa triển khai FPS biến thiên đầy đủ, chưa có tách nhạc/giọng AI, nhận dạng riêng giọng chồng lấn hoặc redesign toàn bộ giao diện.
- RC150: hợp nhất ngân sách inference thực tế cho các đường còn lại và đa engine; RC151: tối ưu Hybrid/OCR; RC152: workspace; RC153: nghiệm thu model thật. Không xem các hạng mục này đã hoàn thành.
