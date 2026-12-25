# RC1081 – Adaptive Recovery Convergence

Nền RC1080. Phạm vi: tuyến Whisper chọn lọc khi bật quét bù cao; kết nối
`pipeline_recovery → recall_verifier → recall_alignment → final coverage`.
Không thêm mô hình, không tăng giới hạn suy luận, không thêm tab.

## Chính sách thực thi
- Gộp cửa sổ độc lập trùng **chính xác** start/end trước khi giữ ngân sách.
  Giữ mọi giả thuyết và yêu cầu discovery nếu không còn giả thuyết hợp lệ.
  Không hợp nhất cửa sổ khác biên. Bỏ discovery đã được phủ hoàn toàn; không
  suy diễn đã đủ chữ. Giữ lại vấn đề nội dung/biên khác, không xóa chỉ vì phủ.
- Đối chứng độc lập xác nhận chữ, không thể chọn giữa hai mốc timecode lệch nhau.
  Nếu nhiều view khớp chữ nhưng lệch timecode quá cổng hiện có, chuyển thành
  ứng viên căn chỉnh, không chèn cue tùy tiện. CTC chỉ thực thi nếu hỗ trợ
  ngôn ngữ và còn ngân sách, các trường hợp khác giữ để duyệt.
- Khi đối chứng hoặc CTC xác nhận một phần cửa sổ, trừ phần đã phủ theo
  hợp interval mẫu PCM; giữ phần dư >=80ms để duyệt, không sao chép chữ vào
  phần dư. Dư ngắn hơn vẫn có trong bản đồ hội tụ. Chặn CTC nếu interval đích
  hoàn toàn bằng PCM 0 ngay cả khi mốc CTC đã có trong cache.
- Lượt Whisper phục hồi tiếp theo chỉ được xếp nếu lượt trước phủ thêm tối
  thiểu 10% vùng mục tiêu (sàn 80ms, trần 200ms). Với cải thiện nhỏ hơn:
  giữ cue đã đủ điều kiện, chuyển phần còn lại sang đối chứng độc lập nếu
  cấu hình cho phép, nếu không giữ để duyệt. Không tăng số lượt tối đa.
- Báo cáo mới `recall_audit.convergence` ghi trước/sau theo sample, số mẫu
  được phủ mới, số mẫu mới hở và net ở 5 công đoạn: Whisper phục hồi, đối
  chứng độc lập, tạo cue/căn chỉnh, CTC phục hồi, sau bổ sung từ. Không lấy
  net=0 làm bằng chứng không có thay đổi; có thể vừa phủ thêm vừa hở mới.
  Phân vùng dư theo nguyên nhân và hướng xử lý, mỗi mẫu chỉ tính một lần;
  giữ tối đa 256 vùng hiển thị/nhóm, tổng số mẫu vẫn chính xác.
- Đối chứng còn thiếu ngân sách giữ cửa sổ thực tế; phân biệt số lượt lịch sử
  và phần dư hiện tại. Các cổng trạng thái chưa hoàn thành/lỗi/hủy vẫn giữ.

## Kiến trúc
Module mới recovery_convergence quản lý geometry và báo cáo, không GUI/AI.
Các engine hiện có giữ ngân sách, checkpoint, cổng nhận dạng và hủy tác vụ;
MainWindow tiếp tục dùng báo cáo hiện có. Không tuyên bố đã tách MainWindow
hoàn toàn. Epoch recall chọn lọc tăng RC1081.

## Kiểm thử / giới hạn
- Tập PCM sinh có kiểm soát và ASR/Sherpa/CTC giả lập đo reserve, lượt gọi,
  vùng dư và cổng timecode. Không đo chất lượng thực của model, CER/WER,
  RTF hay RAM trên Windows. Việc giảm số lượt trong trường hợp gain thấp
  đánh đổi bằng việc chuyển phần dư sang review/đối chứng, không chứng minh
  chất lượng chữ được cải thiện trong dữ liệu thực.
- Không xác nhận đã phủ lời chính xác chỉ vì phủ bản đồ VAD, không suy diễn
  PCM không bằng 0 là lời nói. Không có model/video/reference thực trong phiên.
- VERIFY_RC1081.bat --baseline "D:\RC1080\VNVoice"
- BENCHMARK_RC1081.bat --baseline "D:\RC1080\VNVoice"
- VERIFY_RC1081_FULL.bat (xem tùy chọn production_acceptance.py để cấp
  model, dữ liệu mẫu, kiểm thử Windows). reports/rc1081 giữ log và manifest.
