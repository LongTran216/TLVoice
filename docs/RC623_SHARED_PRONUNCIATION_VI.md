# RC623 — Cách đọc tiếng Việt dùng chung

- Tạo giọng: thêm một checkbox Cách đọc tiếng Việt; cùng tham số cho xem trước, nghe thử đoạn và pipeline xuất. Lưu lựa chọn trong metadata dự án TTS.
- Lồng tiếng: checkbox cùng tên, mặc định tắt; truyền qua worker. Sao chép Cue sau bước loại trùng gốc, giữ nguyên timecode, speaker, thứ tự và ID. Nội dung chuẩn hóa được dùng nhất quán cho tổng hợp, khóa cache và đối chứng ASR. Fingerprint kết quả GUI có thêm chính sách phát âm khi bật.
- Đọc tài liệu/audiobook: giữ nguyên chính sách RC622. Không thêm quy tắc phát âm chưa được kiểm chứng. Không đổi model, không tải thêm thư viện.
- Không tự sửa phụ đề gốc; cache có nội dung đọc thay đổi sẽ tạo mới, nội dung không đổi vẫn có thể dùng lại. Tùy chọn Lồng tiếng chưa lưu vào phiên video; cần chọn lại khi mở ứng dụng. Chưa mở rộng đến các workflow tự động hoặc Clone nghe thử độc lập.
- Hai kiểm thử mới kiểm tra TTS dài và Lồng tiếng phân vai, cache và bảo toàn Cue; 273 kiểm thử chọn lọc đạt (reports/rc623_selected_tests.log). Engine giả lập, xử lý audio thực tế trong bộ kiểm thử. Chưa nghiệm thu model VieNeu/Whisper thật, Windows GUI, chất lượng nghe hoặc toàn bộ bộ test; chưa bật INT8/cache thử nghiệm. Không khẳng định tăng tốc suy luận.
