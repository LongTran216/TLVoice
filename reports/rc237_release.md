# RC237 – Advanced Recognition Intelligence

**Nguồn:** RC236 Portable Runtime Acceptance. Phiên bản 18.0.6rc237; không thêm dependency, engine hoặc model. Chỉ một gói RC237, giữ nguyên các cải tiến nền tảng RC236 và hệ thống nghiệm thu.

## Nâng cấp đã tích hợp
- ASR: cùng InferenceDirector cho lượt nhận dạng lại trước đây chỉ có ngân sách cục bộ. Tính cả thời gian duyệt generator, ghi số ứng viên/đã thử/đã sửa/hoãn; không lưu checkpoint retry như đã xong nếu bị từ chối theo ngân sách chung. Tách namespace retry-rc237 để không đọc kết quả cũ theo chính sách mới. Vẫn bảo toàn văn bản nếu ứng viên khác chữ. Dùng một WAV handle, từ chối PCM cắt cụt và xử lý điểm tin cậy bất hợp lệ. Đường recall chọn lọc RC236 vẫn được giữ, bổ sung bảo vệ điểm không hợp lệ.
- VAD: bỏ qua cửa sổ PCM đúng bằng 0 với VAD chuẩn, không bỏ qua tín hiệu nhỏ hoặc thay đổi ngưỡng VAD. Kiểm tra đủ mẫu khi đọc PCM; tìm biên nhóm bằng tìm kiếm nhị phân. Giữ nguyên logic VAD/ASR/OCR và bộ điều phối CPU đã có.
- OCR: SHA-256 trên bộ nhớ ảnh liên tục thay vì tạo bản sao; tính khóa một lần mỗi frame trong lô refinement, tái dùng ở luồng quét, anchor/fallback; cache mặt nạ foreground cho ảnh đúng bằng nhau trong lô. Không giảm tần suất quét hoặc thay điều kiện đồng thuận hai đầu, không mở rộng heuristic gần giống. Giữ công cụ ROI tự động/khoanh vùng và lựa chọn profile hiện có.
- Timecode: Viterbi CTC dùng buffer tái sử dụng, giữ thứ tự ưu tiên khi điểm bằng nhau; bỏ đường không thể đạt do thiếu frame. Tra cứu vùng được chọn qua set, kiểm tra đủ PCM. Giữ nguyên ngưỡng chấp nhận căn chỉnh.
- Phân vai: giữ Sherpa-ONNX và multi-sample embedding/refinement; phân tích pitch dùng chung cửa sổ Hanning, loại dữ liệu số bất hợp lệ; mẫu độc lập có đặc trưng giọng trái ngược sẽ phủ quyết kết luận từ đa số gộp. Đây là gợi ý đặc trưng giọng, không phải xác định giới tính hay cải thiện DER đã đo. Giữ khóa và cơ chế review của RC236.
- Giao diện: trạng thái nhận dạng cho biết số lượt kiểm tra, số cập nhật và số chưa xử lý, cửa sổ VAD PCM 0 bỏ qua. Không xây dựng lại UI; Qt cần thử trên máy đích.
- Đồng nhất tên bản build Portable và version. Kèm script benchmark thuật toán đối chứng với ZIP RC236 do người dùng giữ.

## Kiểm thử
- 407 tệp test chia 21 nhóm, 2.564 đạt, 0 lỗi, 7 bỏ qua (6 Qt, 1 Windows Job Object); tất cả nhóm exit 0. 23 bài mới gồm 600 đối chiếu CTC, kiểm chứng ngân sách, PCM, OCR và pitch.
- Linux/Python 3.13.5. Mã nguồn chạy kiểm thử đầy đủ theo nhóm; script benchmark thêm sau hồi quy và đã chạy trực tiếp. Không thay đổi runtime sau lượt hồi quy. Xem `rc237_regression/summary.json`, các JUnit/log; tổng 2.571 bao gồm 7 skipped (có module collection skip).
- A/B thuật toán: CTC 26,518 → 12,333 ms (2,15x); xử lý lô refinement OCR 6,350 → 2,959 ms (2,15x); foreground ảnh tĩnh 14,818 → 3,567 ms (4,15x). Kết quả A/B bằng nhau. Dữ liệu synthetic/logits và OCR stub, median 7/11 lượt, không phải tốc độ model. Xem `rc237_algorithm_ab.json`.

## Nghiệm thu và giới hạn
- Mục tiêu giảm thời gian ASR/OCR tổng thể và CER/WER/DER/timecode trên dữ liệu thật chưa được đo. Chưa bổ sung thuật toán ROI tracking động mới, engine ASR mới hoặc model phân vai mới; các tính năng tương ứng dùng hệ thống hiện có, không coi là cải tiến mới. CTC tối ưu phần giải mã DP, không thay suy luận ONNX hoặc độ chính xác mốc. Pitch veto có thể tăng số vai cần kiểm tra. VAD bỏ qua PCM 0 chỉ ảnh hưởng phần lập bản đồ, không khẳng định bỏ toàn bộ suy luận.
- Môi trường không có PySide6, Faster-Whisper, Sherpa model hoặc Windows/Portable; các gate trên máy đích vẫn chưa xác nhận. Đây là ứng viên nguồn RC237 đã hồi quy, không chứng nhận production. Không dùng kết quả RC236 để chứng nhận RC237.

## Chạy trên Windows 11
Từ thư mục VNVoice: `VERIFY.bat`; `VERIFY_GUI.bat`; `VERIFY_DPI.bat`.
`VERIFY_PRODUCTION.bat --output reports\rc237_windows --tests --test-shard-size 20 --models --speech "D:\sample.wav"`
Đối chứng thuật toán với ZIP tin cậy (sửa đường dẫn phù hợp):
`.venv\Scripts\python.exe scripts\benchmark_rc237_algorithms.py --baseline "D:\VNVoice_18_RC236_Portable_Runtime_Acceptance_Source.zip" --output reports\rc237_ab_windows.json`
Để đánh giá model thật: `BENCHMARK_RECOGNITION.bat run --help` và `BENCHMARK_RECOGNITION.bat compare --help`; dùng cùng video, cấu hình model, nguồn tham chiếu, trạng thái cache, máy tính giữa hai bản.
