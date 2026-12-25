# RC1086 — Adaptive Recovery Convergence Candidate

Bản tiếp nối VNVoice_RC1086_Unified_Recognition_Recovery_Candidate.zip,
giữ nguyên version 18.0.268rc1086 do nghiệm thu môi trường đích chưa đủ.

## Phạm vi tích hợp
- Trong luồng high-recall/adaptive, kiểm chứng PCM gốc của từng token native,
  không chỉ toàn câu. Token có timestamp nhưng nằm hoàn toàn trên PCM zero
  khiến câu chưa đủ bằng chứng. Không suy luận rằng PCM nonzero là lời nói.
  Segment không có native words thật vẫn được hỗ trợ; cấu trúc native lỗi
  không được biến âm thầm thành segment-only trong đối chứng độc lập.
- Nếu lượt 1 không có câu nào có thể qua chốt PCM bắt buộc, không thực hiện
  lượt xác nhận chỉ để đồng ý với giả thuyết đó. Chuyển vùng về điều tra âm
  học/duyệt hoặc đưa vào hàng đợi khám phá độc lập nếu có engine khác phù hợp.
  Nếu chỉ một phần câu hợp lệ, vẫn cho phép đối chứng và thu hồi các câu
  nguyên vẹn phù hợp; không cắt ghép chữ/timestamp từ token không hợp lệ.
- Guard cũng áp dụng cho context ngắn, native projection, xác nhận raw và
  giả thuyết từ Whisper chuyển đến engine độc lập. Không tự đổi timecode.
- Đối chứng độc lập ghi nhận rõ: không có PCM, token bất hợp lệ, thiếu kết
  quả, mâu thuẫn nội dung, cần căn chỉnh, hoãn ngân sách hoặc đề xuất hợp lệ.
  Giữ nguyên lịch sử budget khi có thông tin mới; ưu tiên PCM và alignment
  hơn một budget denial lịch sử. Nếu thật sự có độc lập đang chờ, giữ queue.
- Nếu tất cả vùng chưa phủ thuộc nhóm nghe/đổi chiến lược thì đề xuất nghe
  đối chứng trước khi lặp ASR; phần chưa phân loại vẫn có thể phục hồi.
- Báo cáo numeric-only bổ sung lượt xác nhận bỏ qua, thời lượng đầu vào
  tiềm năng không cần đối chứng, số mẫu PCM được phủ bởi đề xuất độc lập
  và thống kê kết quả theo hướng xử lý. Đây không phải thước đo đúng chữ.
- Giữ các giới hạn call/audio/wall và director CPU từ bản trước. Không thêm
  model hoặc cấu hình dependency. Không tự tăng budget. Có thể cần thao tác
  duyệt thêm vì điều kiện native evidence nghiêm ngặt hơn.

## So sánh có kiểm soát
Dùng WAV PCM thật được tạo (16kHz mono, nửa đầu sample khác zero, nửa sau
zero) cùng decoder lập trình sẵn trả câu gồm hai token, token thứ 2 chỉ nằm
trong vùng zero. Kịch bản kiểm tra logic, không phải corpus phát âm.
- Whisper adaptive: baseline 2 lượt / 32.000 sample, chấp nhận câu sai theo
  điều kiện của kịch bản; candidate 1 lượt / 16.000 sample, giữ vùng để duyệt.
- Đối chứng độc lập cùng giả thuyết: baseline 1 lượt và chấp nhận; candidate
  0 lượt, không chấp nhận.
- Mẫu PCM rất nhỏ nhưng toàn vùng nonzero: cả hai 2 lượt và cùng đề xuất.
- Text-only từ independent: candidate giữ cả chứng cứ budget cũ và lý do
  cần timecode, hành động ưu tiên căn chỉnh; baseline mất lý do budget cũ.
- 12 test mới bổ sung vào cổng source. Fixture WAV lời thoại có thật vẫn
  được sử dụng trong các nhóm hồi quy từ các bản trước.
- Không dùng wall-time script mô phỏng để tuyên bố Faster-Whisper nhanh hơn.
  pcm_confirmation_avoided_seconds là độ dài context của lượt xác nhận
  đã loại khỏi kế hoạch, có thể vốn được cache hoặc bị ngân sách từ chối.
  Đo paired_comparison.json có số lượt đi vào decoder thật của kịch bản mô phỏng.

## Nghiệm thu
Xem reports/rc1086_adaptive_convergence_candidate/source_gate/acceptance.json,
target_attempt/acceptance.json, paired_comparison.json.
Cổng target Linux/Python 3.12 không đáp ứng Windows 11/Python 3.11.
Thiếu GUI và model runtime; chưa chứng nhận chất lượng ASR/TTS/Sherpa/CER/WER
trên corpus người dùng; chưa đóng gói portable model offline hoàn chỉnh.
Bản ZIP là mã nguồn đầy đủ của ứng viên, không phải bản production.

Chạy lại trên máy đích đã cài runtime:
    uv run python scripts/verify_rc1086.py --output reports/rc1086_adaptive_local
    uv run python scripts/production_acceptance.py --output reports/rc1086_adaptive_target --tests --require-lock --models --speech tests/media/rc52/narration.wav --model medium
Các thư mục output phải chưa tồn tại.
