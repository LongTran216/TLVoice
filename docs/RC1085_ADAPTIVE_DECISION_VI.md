# RC1085 — Adaptive Recognition Decision Engine

Phiên bản 18.0.267rc1085, tiếp nối nguyên bản RC1084.
Phạm vi là quyết định phục hồi theo vùng hội thoại, không thay đổi engine
ASR, TTS, diarization, dịch, font, render hoặc layout. Không yêu cầu model mới.

## Quy trình khép kín

1. Điều phối xác định vùng thiếu và ngân sách. Nhận dạng theo cụm trên PCM
   nguyên gốc, kiểm tra cấu trúc kết quả, kiểm tra tín hiệu từng cue.
2. Nếu toàn bộ lượt cụm thực sự trả về danh sách trống, đúng ngôn ngữ cụ thể,
   và ngữ cảnh thật của một vùng nguyên vẹn chưa có cơ hội chạy, lưu bằng chứng
   chuyển bước. Không lưu lời thoại, không kết luận vùng không có lời.
3. Khi chạy lại chế độ Cân bằng tự động với khôi phục phiên được bật,
   kiểm tra khóa dự án (nguồn/cue/bản đồ giọng nói/cấu hình) và fingerprint
   PCM/model/options. Chỉ nhận vùng nguyên vẹn khớp tuyệt đối. Ưu tiên kết quả
   cache dương hợp lệ; nếu không có, chuyển thẳng tới ngữ cảnh thật.
4. Vẫn áp dụng ngân sách như cũ. Toàn bộ vùng đã thử chỉ được xác nhận khi
   đủ bằng chứng về lượt chính/lượt ngữ cảnh hoặc PCM bằng 0, không có xung đột.
   Vùng chưa được kiểm tra tiếp tục chờ. Không tự chèn phụ đề.
5. Mỗi cue phục hồi theo cụm/ngữ cảnh/đối chứng độc lập được kiểm tra trên
   chính đoạn PCM gốc tương ứng. Nếu toàn bộ mẫu bằng 0, không dùng cue đó
   để chứng minh đã lấp vùng; giữ vùng để nghe/duyệt. Kiểm tra tương tự ở
   nhận dạng tại điểm. Không dùng RMS ngưỡng để loại tiếng nói nhỏ và không
   kéo giãn timecode hoặc chỉnh nội dung. Phần nhạc xử lý bằng pipeline riêng.
6. Khi thay đổi nguồn, mô hình, tùy chọn, cue, phạm vi hoặc xóa lịch sử, không
   sử dụng receipt cũ. Thao tác thủ công, chế độ sâu và ngôn ngữ tự động không
   dùng cơ chế này. Không mở rộng ngân sách, không bắt buộc tải model.

## Kết quả đối chứng

Tệp thật trong kho: tests/media/rc52/narration.wav, 16 kHz mono.
Decoder kịch bản cố định (không phải model Whisper). Cùng ngân sách và vùng
500–960 ms, 4000–5000 ms, 8500–9548 ms. RC1084 và RC1085 dùng lượt đầu giống nhau
(33728 + 35968 mẫu). Phiên tiếp tục RC1084 dùng 7360 + 24960 mẫu (2.020 s);
RC1085 dùng 24960 mẫu (1.560 s), giảm 22.77% lượng âm thanh đưa vào decoder
và từ hai lượt thành một lượt. Cả hai hoàn tất vùng đích và không tạo lời giả
trong thử nghiệm trống. Ở thử nghiệm chèn hai giả thuyết phối hợp, RC1085 loại
cue 100–200 ms (PCM toàn 0) và giữ cue 550–800 ms nguyên văn/timecode trong
cả lượt cụm lẫn ngữ cảnh. RC1084 nhận cả hai.

Không suy diễn đây là tốc độ chạy thực tế, WER/CER hoặc độ chính xác chung.
Khả năng loại lời sai trên PCM không bằng 0 và phát hiện hội thoại bị bỏ sót
vẫn cần model thật và dữ liệu tham chiếu.

## Nghiệm thu và sử dụng

- Chạy START/INSTALL theo quy trình sẵn có; giữ thư viện model hiện tại.
- Báo cáo source: reports/rc1085_source_gate/acceptance.json; các benchmark
  JSON trong cùng thư mục; target attempt: reports/rc1085_target_attempt/acceptance.json.
- VERIFY_RC1085.bat nhận các tham số baseline của RC1081, RC1082 gốc,
  RC1082 Completion Integrity, RC1082 Source Closure, RC1083 và RC1084
  (xem scripts/verify_rc1085.py --help).
- VERIFY_RC1085_FULL.bat chạy kiểm tra regression môi trường đích. Có thể thêm
  --models --speech đường_dẫn_WAV --model small. Chỉ chứng nhận production khi
  tất cả bước yêu cầu trên Windows 11 / Python 3.11 CPU, model thật, DPI,
  portable offline và benchmark nội dung tham chiếu đạt.
- Gói hiện tại là ứng viên mã nguồn ZIP, không chứa môi trường/model portable.
  Môi trường hiện tại Linux/Python 3.12 không đủ điều kiện nghiệm thu production.
