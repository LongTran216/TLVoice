# RC1078 — Intelligent Recognition Orchestrator (ứng viên mã nguồn)

Nền RC1077, mã phiên bản 18.0.260rc1078. Không bổ sung model, không đổi thuật toán nhận dạng/đối chứng hoặc chính sách beam mặc định. Mục tiêu: tái sử dụng đúng bằng chứng, tránh bỏ kiểm chứng trên phạm vi mới và phân biệt kết thúc worker với chất lượng phụ đề.

## 1. Đường xử lý chính

MainWindow → kiểm tra hàng đợi/Timeline, nguồn, khóa vai, model, cấu hình → transcribe_video hoặc recognize_visual (Hybrid) → bộ guard nguồn/cancellation → chuẩn bị PCM và nhận dạng chính → speech map, rescan chọn lọc → retry/verification/gap recovery hiện hữu → căn chỉnh/kiểm chứng cuối → outcome → callback kiểm tra snapshot, giao dịch bảng → báo cáo, xuất ứng viên ASR như trước.

- `recognition_rescan_cache.py`: cache quét bù VAD tự động Speech-First. Khóa theo SHA-256 PCM mono s16le 16 kHz, runtime/model VAD, vùng câu đã phủ và vùng lời nói loại khỏi lượt quét. Không cache kết quả lỗi, hủy hoặc lượt hoãn quiet-patch. Kiểm tra schema, checksum, hình học, runtime, PCM và reparse point; tối đa 4 MiB/entry, LRU mềm 32 MiB/64 entry. Dùng single-flight hiện có, không tạo hàng đợi riêng. Bật theo tùy chọn checkpoint; không can thiệp quét thủ công. Cache âm học chỉ là bằng chứng đã quan sát, không xác nhận khoảng lặng hoặc đủ lời thoại.
- `recognition_recovery_state.gap_aggregate_scope`: ràng buộc checkpoint tổng hợp verified vào bản đồ VAD sau rescan, không dùng aggregate cũ khi scope đổi hoặc quét bù thất bại/chưa đủ. Giữ tên thư mục raw/pass; không xóa file cũ. Thay khóa aggregate là có chủ đích; các cache khác vốn có epoch/identity riêng nên khả năng tái sử dụng xuyên phiên bản phụ thuộc tính tương thích của chúng.
- `recognition_outcome.py`: result tương thích list; từ chối nguồn bị sửa hoặc hủy trước khi trả về, không đổi hợp đồng return_words. Phân biệt chưa hoàn thành (không có câu, map chưa phủ, đối chứng mơ hồ, nguồn AAC phục hồi hoặc lỗi rescan), tạm dừng (ngân sách/lượt kiểm tra bị hoãn) và cần duyệt (đã xử lý, không có tham chiếu con người). Không suy ra độ chính xác chỉ từ worker kết thúc.
- `recognition_publication.py`: bảo toàn snapshot bảng và metadata trước khi thay toàn bộ; lỗi cập nhật phục hồi dữ liệu cũ, lỗi rollback báo riêng. Không xóa undo trước khi giao dịch thành công. Sau khi nhận dạng lại, speech map cũ không được dùng nếu không có map mới. Kiểm tra nguồn, bảng, khóa vai, tùy chọn trước công bố và sau hộp thoại Hybrid. Chặn nhận dạng thay toàn bảng nếu có câu khóa vai; người dùng có thể mở khóa rõ ràng hoặc dùng phục hồi vùng.
- Worker, run_profiled, JobStore và trạng thái GUI ghi outcome riêng. Báo cáo thao tác GUI và thực thi worker là hai phạm vi khác nhau. Kết quả một phần vẫn giữ được làm ứng viên, có thể xuất SRT như quy trình trước; không gắn nhãn xác nhận đủ lời. Không tự xác nhận OCR, phân vai hoặc chỉnh sửa phụ đề.
- Telemetry tách số lượt VAD và mẫu PCM tránh được khỏi số lượt mới; bộ đếm gốc trong evidence là lịch sử của lượt quét ban đầu.

## 2. Benchmark đối chứng

`scripts/benchmark_rc1078_recognition.py` chạy hai cây nguồn trong subprocess tách biệt, 45 giây PCM tự tạo có vùng lời nói mô phỏng. Dùng engine ASR/retry/gap và VAD giả lập quyết định; đường điều phối thực, cache và kiểm tra phạm vi thực. Ba lượt: cold, warm, đổi scope (tắt quét bù). Yêu cầu rows và bản đồ bằng chứng khớp; warm không gọi lại VAD, giữ primary và aggregate chính xác; đổi scope bắt buộc kiểm chứng lại aggregate.

Kịch bản này tránh 3 lượt VAD và 704.000 mẫu PCM (44 giây ở 16 kHz) trên lượt warm, đồng thời sửa trường hợp RC1077 không chạy lại recovery khi phạm vi VAD thay đổi. Không đồng nghĩa giảm 44 giây thời gian xử lý; không phải đo ASR/Whisper thực hoặc RAM toàn chương trình. Xem số liệu và điều kiện chính xác tại reports/rc1078/benchmark.json.

## 3. Nghiệm thu

Cổng nguồn bắt buộc baseline RC1077:
    VERIFY_RC1078.bat --baseline "D:\RC1077\VNVoice"
    BENCHMARK_RC1078.bat --baseline "D:\RC1077\VNVoice"
    VERIFY_RC1078_FULL.bat --models --speech "D:\test\speech.wav"

Báo cáo gồm syntax, inventory AST, tập trung unittest, benchmark, fingerprint nguồn. Chạy Windows 11 CPU-only RAM 16GB, Qt/DPI, full pytest và model thực tế trước Final. Không chứng nhận portable, chất lượng thực hoặc giảm RAM nếu chưa đo trên máy đích. Một test historical GUI fixture được bổ sung snapshot/restore theo giao dịch mới, vẫn giữ tiêu chí trước. RC1078 ưu tiên đường ASR toàn video và Hybrid; không hợp nhất thuật toán timing/lexical validator hay thay đổi phương pháp nhận dạng nhạc/giọng.

## 4. Tiếp theo

Đo trên bộ video có phụ đề tham chiếu, CER/WER, vùng bị sót, sai lệch timecode, số decode và RAM. Tách tiếp toàn bộ controller ASR/timing/mixed-review nếu kiểm thử runtime đủ. Không mở rộng ngân sách hoặc tự thay đổi câu đã duyệt chỉ vì phát hiện vùng VAD.
