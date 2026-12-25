# RC1079 · Adaptive Recognition Quality Controller

Nền RC1078. Không đổi mô hình, cấu hình CPU, bố cục hay tuyến nhận dạng chính.

## Thay đổi đường chạy chính thức

- `subtitle_ai.transcribe_video → asr_recovery.recover_gaps`: đọc PCM mono 16 kHz theo
  vùng đã giới hạn. Nếu toàn bộ **mục tiêu** là số 0 tuyệt đối (kể cả khi phần ngữ
  cảnh mượn có âm thanh), không chạy ASR, cũng không đọc lại giả thuyết đã cache.
  Giữ vùng mâu thuẫn trong báo cáo chưa xác minh; không coi là đã nhận dạng.
  Không lọc theo RMS; tín hiệu 1 đơn vị PCM vẫn có quyền được kiểm chứng.
- Khi chia đảo VAD dài thành cửa sổ tối đa 15 giây, phần cuối ngắn hơn 200 ms
  được điều chỉnh ranh giới chia để không mất mẫu. Vẫn áp dụng giới hạn ngân sách
  và số ứng viên; nếu bị hoãn, báo cáo riêng, không tự mở rộng ngân sách.
- Đổi namespace kết luận tổng hợp (v3); cache bằng chứng riêng không được dùng để
  vượt qua cổng PCM mới. Không hứa giữ cache giữa mọi bản RC.
- `recognition_quality_controller.final_quality`: kiểm tra bản đồ thoại trên cue
  cuối, cộng thời lượng theo hợp các khoảng mẫu, không đếm lặp. Vùng >=200 ms gợi ý
  phục hồi; 80–199 ms chỉ gợi ý nghe lại, không tự thêm chữ. Vùng <80 ms không được
  nâng thành nghi sót lời theo quy tắc này. Bằng chứng ASR/CTC cũ vẫn được giữ.
- Đưa số vùng, mã lý do, hướng xử lý và danh sách giới hạn 256 vùng/mục vào coverage,
  báo cáo thời gian worker và báo cáo chất lượng giao diện. Cảnh báo tiếng Việt
  không gắn nhầm vào dòng phụ đề. Hoãn kiểm chứng CTC/independent được phân loại
  paused nếu không có lý do chưa hoàn thành nghiêm trọng hơn.

## Giới hạn
Cổng PCM chỉ loại bỏ **cả mục tiêu** bằng 0; không chứng minh nội dung đúng ở
cửa sổ có cả tiếng và khoảng lặng. VAD không phải lời thoại chuẩn; timecode âm học
không phải xác nhận vị trí từng từ. Bộ điều phối gợi ý bước kế tiếp; không tự thực
hiện thêm suy luận khi người dùng chưa yêu cầu hoặc khi hết ngân sách.
Các vùng OCR phủ trên timeline không chứng minh lời nói tương ứng.
Không có dữ liệu video mẫu/reference của người dùng trong đợt này, không đo CER,
WER, RTF, RAM thật hay nghiệm thu khả năng cài portable trên máy Windows.

## Nghiệm thu tái lập
- Windows sau khi cài: `VERIFY_RC1079.bat --baseline "D:\RC1078\VNVoice"`
- Benchmark: `BENCHMARK_RC1079.bat --baseline "D:\RC1078\VNVoice"`
- Full gate: `VERIFY_RC1079_FULL.bat` (xem tùy chọn của production_acceptance.py
  để cung cấp video/giọng thật, cấu hình model và bộ kiểm thử).
- Báo cáo nguồn ở `reports/rc1079`: JSON, log kiểm thử, module graph,
  benchmark bằng PCM sinh có kiểm soát và ASR giả lập, manifest thay đổi.
- Các fixture hồi quy ASR giả lập vốn dùng PCM bằng 0 được đổi sang tín hiệu
  không bằng 0 khi mục đích là kiểm tra đường suy luận, không phải im lặng.
