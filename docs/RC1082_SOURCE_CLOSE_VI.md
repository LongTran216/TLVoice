# RC1082 – chốt phạm vi mã nguồn và thử nghiệm tệp media

Phạm vi tích hợp phục hồi và checkpoint của RC1082 đã qua các cổng mã nguồn. Bổ sung 6 kiểm thử với video/PCM và SRT tham chiếu trong tests/media/rc52, 16 lượt kiểm thử unittest ngoài nhóm nhận dạng. Không chứng nhận production.

- 411 lượt chạy đạt (7 lượt nằm ở hai nhóm); 16 nhóm đạt; 1958 tệp Python kiểm tra cú pháp; 16 điều kiện benchmark mô phỏng đạt.
- FFmpeg 7.1.6 trên Linux: video thoại 12 giây, PCM mono 16 kHz 16-bit, giải mã 192512 frame (12.032 giây bao gồm AAC padding), cache hit và WAV byte-identical; cache lỗi giải mã lại; hủy giữ nguyên đích.
- Ghép narration và video: 12.000 giây, 1 video/1 audio/0 subtitle stream. Đối chiếu ba vùng thoại với WAV tham chiếu: hệ số tương quan 0.9999917, 0.9999770, 0.9999905 (đo trực tiếp); ngoài vùng thoại và biên bảo vệ 64ms có peak 0. Không phải CER/WER hoặc kiểm thử ASR.
- Căn chỉnh 250ms với SRT tham chiếu: đề xuất đúng 2 dòng không khóa; dòng khóa giữ nguyên. Bỏ câu giữa 991ms được phát hiện chính xác từ các span tạo theo SRT tham chiếu, không phải VAD thực.

Báo cáo hiện tại:
- reports/rc1082_source_close/acceptance.json (source gate PASS).
- reports/rc1082_target_attempt/acceptance.json (production attempt INCOMPLETE).
- Báo cáo các thư mục rc1082, rc1082_completion, rc1082_integrated là lịch sử các bản trước.

Đã chạy production_acceptance --tests --models với narration.wav, small và timeout 30s. Môi trường Linux/Python 3.12, không có package dự án cài đặt, soundfile/torch/Faster-Whisper/Sherpa/PySide6/pytest; target Python, target OS, package, startup, regression, DPI và 3 smoke model không đạt do điều kiện môi trường. Không tuyên bố kết quả này là lỗi mô hình hay đã kiểm thử trên Windows. Cần chạy lại trên máy Windows 11 CPU-only 16 GB đã cài model. Portable Offline chưa kiểm thử.

Tái lập source gate (sau khi giải nén các baseline):
```bat
VERIFY_RC1082.bat --baseline "D:\RC1081\VNVoice" --session-baseline "D:\RC1082_goc\VNVoice" --mixed-baseline "D:\RC1082_completion\VNVoice"
VERIFY_RC1082_FULL.bat --models --speech "D:\data\speech.wav" --model small
```
