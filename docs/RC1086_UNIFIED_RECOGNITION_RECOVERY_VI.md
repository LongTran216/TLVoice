# RC1086 – Unified Recognition & Recovery Candidate

Tiếp nối Unified Workflow Publication, giữ phiên bản 18.0.268rc1086 vì chưa
đủ chứng cứ nghiệm thu production trên Windows. Phạm vi này không thay đổi
engine, model hoặc cấu hình dependency của người dùng.

## Quy trình
1. Chỉ sử dụng hướng dẫn khớp đúng ảnh chụp nguồn/bản đồ/cue hiện tại.
2. Phân luồng: mâu thuẫn PCM/VAD → nghe nguồn; biên thời gian → kiểm chứng
   timecode; nghi sai chữ chưa có xung đột → kiểm chứng nội dung ưu tiên.
   Bản đồ toàn nguồn đã hợp lệ và có tín hiệu, nhưng bao phủ dưới 50% độ dài
   cue, chỉ là tín hiệu cần nghe, không phải bằng chứng không có lời.
   Bản đồ một phần/trống không dùng làm bằng chứng âm học âm tính.
3. Kiểm chứng thủ công vẫn có thể chọn cue đủ điều kiện; giới hạn cửa sổ,
   hai cấu hình giải mã cùng model, khóa vai/karaoke và timecode vẫn giữ.
4. Nếu model có word timestamps nhưng mâu thuẫn với văn bản, thiếu xác suất
   hoặc sai hình học, không hạ xuống kết quả segment-only một cách âm thầm.
   Segment thực sự không có word timestamps vẫn có thể được kiểm chứng.
   Vùng không đủ chứng cứ giữ nguyên. Checkpoint strict tách khỏi cache cũ;
   lần đầu có thể phải giải mã lại cue, không xóa các cache khác.
5. Đọc một khối PCM tối đa 26 giây để kiểm tra từng token (hoặc đọc từng
   khối không quá 1 giây nếu gọi API với vùng lớn hơn). PCM cắt cụt bị loại.
   Giữ phép kiểm tra zero chính xác, không dùng RMS làm điều kiện loại.
6. Kết quả GUI chỉ công bố sau callback kiểm chứng, ghi nhận trạng thái
   needs_review/incomplete; không tự suy ra hoàn thành từ việc ASR trả dữ liệu.
   Khi sửa chữ, lưu session theo transaction; không tự sửa vai/timecode.
   Nếu từ chối duyệt, stale hoặc thiếu kết quả, không công bố thành công.
   Trạng thái reported là đã có báo cáo, không có nghĩa mọi đề xuất đã áp dụng.

## Chứng cứ kiểm thử
- 25 nhóm, 519 lượt unittest thành công, 1984 file Python parse hợp lệ.
- 7 test mới: phân luồng và snapshot, bản đồ một phần, lựa chọn thủ công,
  cổng chất lượng, số lần đọc PCM và nguồn cắt cụt, cache strict, receipt/callback.
- So sánh PCM với bản Unified Workflow Publication trên mẫu PCM nhân tạo
  20s gồm 100 token giả lập: 100 → 1 lần readframes, kết quả chữ giống nhau.
  Đo 100 lần lặp tại máy kiểm thử: 0.085627s → 0.042607s.
  Một mẫu WAV thật cùng token giả lập cho kết quả guard giống nhau.
  Đây chỉ là benchmark bước kiểm tra PCM, không phải tốc độ hay độ chính
  xác Faster-Whisper. Không dùng CER/WER của decoder mô phỏng làm kết quả thật.
- Kịch bản decoder mô phỏng: 5 lần giải mã, 72.608 mẫu, không có đề xuất
  sai trong phạm vi kịch bản; không phải benchmark mô hình.
- Báo cáo: reports/rc1086_unified_recognition_recovery_candidate.

## Nghiệm thu còn thiếu
Target Windows 11 + Python 3.11 + CPU/16GB, GUI/DPI, pytest đầy đủ, model
ASR/TTS/Sherpa, benchmark trên corpus thật và đóng gói portable offline.
Đã thử chạy production_acceptance; Linux/Python 3.12 và thiếu dependency
PySide6, soundfile, torch, faster_whisper, pytest, vieneu, sherpa_onnx;
các probe đích không đạt, không đánh đồng với test hồi quy source.
Cổng source không chứng nhận release hoặc chất lượng model.

## Chạy lại (trên môi trường đã cài dependency)
    uv run python scripts/verify_rc1086.py --output reports/rc1086_local_source
    uv run python scripts/production_acceptance.py --output reports/rc1086_local_target --tests --require-lock --models --speech tests/media/rc52/narration.wav --model medium

Chọn thư mục output chưa tồn tại. Không tải model vào máy tự động qua các
lệnh nghiệm thu. Không cần bổ sung model mới vì thay đổi là quyết định,
kiểm chứng và công bố kết quả.
