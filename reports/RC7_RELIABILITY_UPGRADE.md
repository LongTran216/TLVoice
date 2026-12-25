# RC7 Reliability & Translation Workspace — 18.0.5rc2

Nguồn: VNVoice_RC7_Compact_Mixer_Layout_Development(1).zip, 18.0.5rc1.
Đây là development snapshot, không phải RC8 hoặc bản nghiệm thu RC7.

| Phạm vi | Phát hiện | Thay đổi | Giới hạn |
|---|---|---|---|
| Queue runtime | failed được liệt kê resumable nhưng runner không nhận | retrying -> validating; giữ checkpoint; cấm checkpoint 100% | Desktop FIFO chưa được nối với JobStore bền vững; concurrent owners chưa xử lý |
| TTS dài | Header WAV có thể khai báo nhiều frame hơn thực tế | kiểm tra frame cuối | Không xác minh chất lượng âm thanh/model, chưa xử lý đồng thời API/GUI dùng chung cache |
| TTS đơn | engine ghi trực tiếp đích | staging cùng ổ đĩa, kiểm tra duration, atomic replace | Không nghiệm thu VieNeu, clone rollback chưa làm |
| Render | File ASS cố định theo tên đầu ra, có thể bị ghi đè lúc queue | snapshot cue và style, thư mục tạm riêng cho mỗi render, cleanup | GUI render Windows chưa kiểm chứng; đầu ra ASS phụ không còn được tự tạo, dùng nút xuất ASS riêng |
| OCR PDF | thiếu cancellation, timeout, progress GUI | từng trang, timeout 120s cho mỗi bước render/OCR, 1 thread render, đóng ảnh | Hủy giữa bước, không giết inference đang chạy; chưa chạy Tesseract/Poppler thực tế |
| Dịch | nguồn dùng chung ASR, khó tìm; Gemini controls chiếm chỗ | nguồn riêng, OPUS zh->vi tự chọn, ẩn điều khiển Gemini offline | Qt chưa chạy; HY/OPUS trọng số chưa kiểm tra; resume offline chưa làm |
| ASR/Phân vai/Mixer/Xóa sub | backlog còn mở | giữ nguyên thuật toán hiện có | không có bằng chứng tăng độ chính xác mới |
| Installer/Portable | đã có scripts FFmpeg/model/offline | giữ nguyên dependency và script | chưa chạy PowerShell hay build portable Windows |

## Kiểm thử
- Baseline: 480 passed, 1 skipped, Linux Python 3.13.5 (không phải Python 3.11 mục tiêu).
- Sau thay đổi chính: 486 passed, 1 skipped.
- Sau chỉnh label và version cuối, thêm test TTS rollback: 15 targeted passed (gồm 7 test mới); compileall src/scripts thành công.
- Không có PySide6, faster_whisper, sherpa_onnx, vieneu trong môi trường kiểm tra. FFmpeg có sẵn. Không khẳng định GUI hay model thật đã qua kiểm thử.

## Nghiệm thu tiếp trên Windows
1. INSTALL.bat; VERIFY.bat; VERIFY_WORKSPACE.bat; chạy RUN.bat.
2. Kiểm tra 100/125/150% DPI, thu/phóng tất cả tab; chuyển engine dịch nhiều lần; kiểm tra OPUS và Gemini.
3. Render hai job có tên đích giống nhau và phụ đề khác nhau; kiểm tra không lẫn nội dung. Đầu ra cuối cùng theo thứ tự hàng đợi.
4. OCR PDF nhiều trang, kiểm tra dừng và lỗi timeout; TTS dài dừng/chạy lại với chunk lỗi; kiểm tra file đích khi engine thất bại.
5. Đo ASR CER/WER, sai số timecode, DER và nhãn giọng trên dữ liệu có nhãn; đo RAM/CPU, kiểm tra model offline, chạy portable sạch khi ngắt mạng.
6. Giữ toàn bộ BACKLOG.md / REQUIREMENTS_MATRIX.md; không đóng gate RC7 trước khi có bằng chứng.
