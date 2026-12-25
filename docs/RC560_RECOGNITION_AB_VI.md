# RC560 – Nghiệm thu nhận dạng A/B

RC560 mở rộng BENCHMARK_RECOGNITION.bat và BENCHMARK_SUITE.bat, không đổi engine ASR của RC559. Không cần model mới. Mục tiêu: so sánh trên cùng dữ liệu, không suy diễn tốc độ/độ chính xác từ unit test.

## Chuẩn bị trên Windows
- Giải nén RC550, RC559, RC560 vào thư mục riêng; cài môi trường và cùng model Faster-Whisper Medium, cùng FFmpeg. Không cập nhật model giữa các lượt. Các đường dẫn bên dưới chỉ là ví dụ.
- Tạo `examples/media` trong RC560. Chọn ít nhất ba video khác nhau: hội thoại rõ, câu ngắn/nhỏ tiếng, nhạc nền/tạp âm. Đặt tên theo `examples/recognition_dialogue_ab.json` hoặc sửa manifest. Tạo SRT nguyên ngữ đã nghe duyệt, gồm cả câu cảm thán, mốc thời gian chính xác, không dùng SRT tự động chưa kiểm tra làm chuẩn. Đổi language nếu cần.
- Chạy PowerShell tại thư mục VNVoice RC560, không chạy ứng dụng khác nặng CPU/RAM. Kết quả phải là thư mục mới.

```powershell
.\BENCHMARK_SUITE.bat run examples\recognition_dialogue_ab.json D:\Bench\RC550 --target D:\VNVoice_RC550\VNVoice
.\BENCHMARK_SUITE.bat run examples\recognition_dialogue_ab.json D:\Bench\RC560
.\BENCHMARK_SUITE.bat compare D:\Bench\RC550\suite.json D:\Bench\RC560\suite.json | Out-File -Encoding utf8 D:\Bench\compare.json
```

Có thể chạy RC559 tương tự để xác nhận RC560 không đổi thuật toán. Mỗi job là tiến trình mới, tắt checkpoint; mỗi suite chạy tuần tự, tránh chạy song song. Hash nguồn, chuẩn và model kiểm tra trước/sau; so sánh báo cáo từ cùng harness. `--target` dùng Python của bản được cài, do đó môi trường/package khác sẽ bị từ chối. Không cần tải model khi chạy suite offline; model phải có sẵn.

## Báo cáo
- CER trên văn bản chuẩn hóa; WER trên đơn vị tách theo khoảng trắng cho một số ngôn ngữ. Tiếng Trung, Nhật, auto... không báo WER; tiếng Việt đơn vị có thể là âm tiết, không phải từ ghép ngữ nghĩa.
- Số cue chuẩn không được bao phủ thời gian, số cue được bao phủ dưới 50%, và các chỉ số tương ứng trên dự đoán. Không đồng nhất với số câu sai văn bản; không coi cue trống thời gian là chắc chắn ảo giác.
- Tỷ lệ thời gian thiếu, thời gian dư, sai số onset/offset trên tập câu khớp duy nhất; RTF, wall time, CPU parent, RSS cây tiến trình lấy mẫu.
- Tổng hợp theo trung vị mỗi clip, không nhân trọng số clip theo số lần lặp. Gate chất lượng nghiêm ngặt từng lượt, không tự động bật engine. Không đủ dữ liệu -> inconclusive. Các báo cáo cũ không có diagnostic mới không so sánh trực tiếp được với báo cáo mới mà không chạy lại.
- Không có benchmark thật đi kèm bản này: môi trường phát triển không có Faster-Whisper/model/PySide6. Kết quả test chỉ xác nhận bộ đo và logic chấm. Các model phụ, hệ điều hành, tải nền và tính đúng của SRT chuẩn cần kiểm tra thủ công. Benchmark không bao gồm thao tác GUI hay phục hồi thủ công.
