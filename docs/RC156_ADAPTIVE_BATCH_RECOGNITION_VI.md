# RC156 – Adaptive Batch Recognition

## Sử dụng

1. Cài và mở VNVoice như RC155, không yêu cầu model hoặc dependency mới. Faster-Whisper vẫn được ghim 1.2.1.
2. Trong Nhận dạng phụ đề, chọn nguồn ASR hoặc Hybrid; chọn model Whisper đã tải. Chọn **Theo lô CPU · thử nghiệm** tại Chất lượng.
3. Để thực sự thử Batch, mở Tùy chỉnh nâng cao → Tiền xử lý audio → Giữ nguyên (hoặc lọc nhiễu nhẹ/dải giọng). Nếu giữ Tự động · kiểm chứng theo vùng cùng kiểm tra lời bị bỏ sót, ưu tiên Speech-First như Adaptive, không thay đổi ngầm chính sách chất lượng. Gợi ý kế hoạch trên giao diện giải thích điều này.
4. Có thể bỏ chọn tái sử dụng cache ASR để đo lại. Chạy nhận dạng và kiểm tra nội dung/timecode.
5. Xem `projects/recognition_reports/recognition-*.json` → `asr_performance.batch_primary` (hoặc báo cáo benchmark → `evidence.recognition_performance.batch_primary`). `accepted` nghĩa là kết quả qua kiểm tra cấu trúc/heuristic, không có nghĩa là transcript đúng tuyệt đối; `fallback` hoặc `skipped` dùng tuần tự; `checkpoint` dùng kết quả đã lưu.

## Chính sách CPU/RAM ban đầu (chưa nghiệm thu model thật)

- Chỉ thử Batch với nguồn 35–300 giây, từ 2 thread ngân sách trở lên, không dùng đường `return_words` nội bộ hoặc Speech-First.
- Sau nạp model, RAM khả dụng ít nhất 4 GiB (tiny/base/small) hoặc 6 GiB (medium/large/khác). Model nhẹ, RAM khả dụng từ 8 GiB và ngân sách ít nhất 4 thread: batch 4; điều kiện khác đủ chuẩn: batch 2; còn lại tuần tự.
- Không tải model khác. Dùng `BatchedInferencePipeline` của Faster-Whisper với model CPU INT8 đang có; giữ beam, VAD, từ khóa, ngôn ngữ, word timestamps. Hai tùy chọn tuần tự `condition_on_previous_text` và `hallucination_silence_threshold` không chuyển sang API batch vì hành vi không tương đương.
- Kiểm tra hủy tại ranh giới segment, RAM giữa các segment; RAM dưới 1 GiB thì bỏ toàn bộ kết quả batch. Nếu áp lực vẫn nghiêm trọng sau thu gom, cơ chế bảo vệ RC154 có thể dừng an toàn.
- Kết quả rỗng, mốc thời gian bất thường, thiếu word timing, tỷ lệ câu nghi vấn trên 25%, lỗi runtime/import/API: bỏ kết quả batch và chạy tuần tự bằng cùng model, không ghép hai kết quả. Giữ căn chỉnh và phục hồi chọn lọc tuần tự hiện có.
- Checkpoint khóa riêng theo chế độ và phiên bản. Kết quả fallback có thể được lưu; tắt cache khi muốn thử batch lại. Không thay đổi chất lượng mặc định Adaptive.
- Không thể ngắt một native inference đang chạy giữa hai lần yield; Worker Isolation vẫn là tồn đọng.

## Benchmark A/B trên máy đích

Dùng cùng video, phụ đề chuẩn, model và ngôn ngữ. Chọn video 35–300 giây để đủ điều kiện thử batch. Tạo thư mục kết quả mới:

```powershell
.\BENCHMARK_RECOGNITION.bat run "D:\test\video.mp4" "D:\test\reference.srt" "D:\test\RC156-adaptive" --model medium --language zh --mode adaptive --alignment precise --workspace-policy
.\BENCHMARK_RECOGNITION.bat run "D:\test\video.mp4" "D:\test\reference.srt" "D:\test\RC156-batch" --model medium --language zh --mode batch --alignment precise --workspace-policy
.\BENCHMARK_RECOGNITION.bat compare "D:\test\RC156-adaptive\report.json" "D:\test\RC156-batch\report.json" --compare-batch
```

Cờ `--compare-batch` chỉ cho phép một khác biệt cấu hình: adaptive → batch. Các điều kiện khác vẫn phải trùng. Nếu batch không được chấp nhận thực sự thì kết quả cổng chất lượng là `inconclusive` (hoặc `failed` nếu chỉ số suy giảm). So sánh thông thường vẫn nghiêm ngặt. `BENCHMARK_SUITE.bat` cũng hỗ trợ mode batch và cờ so sánh tương tự.

## Các cải tiến kèm theo

- Foreground: đếm pixel bằng count_nonzero; dừng kiểm tra viền khi đã đạt ngưỡng cũ; không tính mặt nạ cho nhóm 1–2 ảnh vì không có nội mẫu để tái sử dụng. Không thay đổi ngưỡng chất lượng, không bật mặc định.
- Giữ lồng tiếng thích ứng RC155 tối đa 3×, kiểm tra audio sau FFmpeg và báo cáo câu tốc độ cao. Chưa triển khai thuật toán tạo giọng tự nhiên mới.
- Hybrid giữ bằng chứng OCR và chính sách chọn lọc hiện có; không miễn kiểm chứng ASR dựa trên Foreground.

## Nghiệm thu và giới hạn

186 test chọn lọc đạt trên Linux. Test entrypoint dùng model mô phỏng, không có faster-whisper/ctranslate2, PySide6, Sherpa thực tế trong môi trường thử. Chưa chạy toàn bộ test, chưa benchmark chất lượng/tốc độ model thật và chưa nghiệm thu GUI Windows. Không khẳng định tăng tốc hoặc chính xác hơn khi chưa có số đo. Unified Evidence Cache toàn hệ thống, Worker Isolation, OCR thích ứng FPS, tối ưu giọng đọc tự nhiên và nghiệm thu Portable đầy đủ vẫn trong backlog.

Tham khảo API: https://github.com/SYSTRAN/faster-whisper (BatchedInferencePipeline; xem bản 1.2.1).
