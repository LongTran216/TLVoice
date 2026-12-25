# RC1080 – Adaptive Acoustic Recovery Engine

Nền RC1079; không thêm mô hình, không tăng giới hạn suy luận, không thêm tab hay
tùy chọn giao diện. Phạm vi ưu tiên tuyến Whisper phục hồi chọn lọc
(`subtitle_ai → pipeline_recovery.recover_selectively`, khi adaptive_gaps bật).
Tuyến `asr_recovery.recover_gaps` cũng được bổ sung cổng PCM cho từng câu mới.

## Điều phối âm học
- Module `acoustic_recovery_views` chọn raw/gain/band theo phổ và năng lượng:
  phổ trong dải, tỷ lệ ngoài dải < 10% không cần FFT lọc bổ sung; ngoài dải
  đáng kể mới cân nhắc lọc. Nếu dạng sóng sau lọc không khác có ý nghĩa hoặc norm
  còn dưới 20% raw thì bỏ view lọc, giữ raw. Gain vẫn theo chính sách hiện có.
- Lọc được tạo tối đa một lần/vùng. Giữ hai cài đặt beam khác nhau và các cổng
  khớp nội dung, timecode, từ có bằng chứng, không chồng cue. Hai beam trên cùng PCM
  không phải hai engine độc lập. Các ngưỡng là quy tắc bảo thủ thử nghiệm trên
  tín hiệu tổng hợp, không phải mô hình phân loại giọng/nhạc/nhiễu.
- Không tăng số lượt bắt buộc; nhánh thử ngữ cảnh khi rỗng/yếu giữ giới hạn cũ.
- Kết quả ASR rỗng, yếu, hoặc không hợp lệ không được lưu thành chứng cứ tiếp tục
  ở phiên sau trong tuyến adaptive. Cache hợp lệ vẫn dùng; trong cùng một phiên,
  các vùng chia sẻ đúng input vẫn có thể tái sử dụng kết quả tạm để tránh lặp.
- Cổng PCM kiểm tra toàn bộ sample cell chạm tới khoảng thời gian của từng câu
  mới, trước khi chèn vào phụ đề, kể cả khi vùng lớn có cả tín hiệu và im lặng.
  Không dùng RMS để loại tiếng rất nhỏ. Cổng tương tự chặn đối chứng độc lập trên
  PCM bằng 0 hoặc cấu trúc giả thuyết có câu nằm trên PCM bằng 0 trong tuyến adaptive.
  Không xóa cue có sẵn; vùng mâu thuẫn vẫn ghi nhận cần duyệt.
- Kết luận cache gap tăng v4; phạm vi recall chọn lọc tăng epoch, tránh tái dùng
  kết luận từ thuật toán cũ. Bổ sung tên checkpoint ngữ cảnh vào chính sách dọn cache.

## Kiến trúc / telemetry
`acoustic_recovery_views` không phụ thuộc GUI; quản lý view và chỉ số.
`pipeline_recovery` giữ điều phối ngân sách, checkpoint và xác nhận nội dung/thời gian.
`recall_verifier` giữ đối chứng text và kiểm tra PCM trước cache hoặc suy luận.
`recognition_report` + `recognition_quality_controller` đưa thông tin ra báo cáo
hiện hữu. Số lần lọc, lọc bị loại, lựa chọn raw/band, checkpoint yếu, câu PCM zero;
không ghi tiêu đề mới hoặc nút mới. Chưa tách toàn bộ MainWindow.

## Giới hạn
Chưa phân loại nhạc nền, người nói chồng lấn hoặc tách nguồn thực sự; chưa tối ưu
dựa trên reference audio/truth. Cổng chỉ chặn khoảng câu hoàn toàn bằng 0; một câu
có chút tín hiệu vẫn có thể sai chữ hoặc timecode. Các đường OCR, CTC, dịch, TTS
khác không được chứng nhận bởi kiểm thử này. Không kết luận CER/WER, tốc độ/RTF,
RAM thực tế từ ASR giả lập. Tập PCM kiểm soát chỉ đánh giá chính sách và đường chạy.
Không có video/reference/model thực tế của người dùng trong môi trường này.

## Tái lập
- `VERIFY_RC1080.bat --baseline "D:\RC1079\VNVoice"`
- `BENCHMARK_RC1080.bat --baseline "D:\RC1079\VNVoice"`
- `VERIFY_RC1080_FULL.bat` (xem tùy chọn production_acceptance.py cho file mẫu,
  mô hình, các phụ thuộc Windows/DPI).
- `reports/rc1080`: acceptance, benchmark, architecture, log, change manifest.
