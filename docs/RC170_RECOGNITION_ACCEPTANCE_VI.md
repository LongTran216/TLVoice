# RC170 – Recognition Acceptance

Nâng cấp từ RC169. Giữ mặc định nhận dạng và các tính năng tài liệu/lồng tiếng. Không thêm thư viện bắt buộc.

- Batch: từ có mốc nằm ngoài câu tương ứng quá 250 ms bị từ chối; kết quả Batch bị loại toàn bộ và dùng đường tuần tự. Snapshot RAM thiếu trường available không đủ điều kiện chọn batch.
- Benchmark: lưu dynamic_scan, hỗ trợ đối chứng smart_hybrid → foreground (OCR hoặc Hybrid), giữ nguyên cấu hình khác. Không coi Foreground đã chạy hiệu quả nếu không có mẫu tái sử dụng; không coi Batch đã chạy nếu phải fallback.
- Nghiệm thu thử nghiệm: chất lượng không giảm trên từng lần chạy, tối thiểu ba nguồn khác nhau và ba lần mỗi clip, tốc độ trung vị từng clip tăng ít nhất 10%, RSS cây tiến trình lấy mẫu tăng không quá 256 MiB mỗi lần. Đây là ngưỡng đề xuất kỹ thuật, chưa phải tiêu chuẩn xác nhận tuyệt đối. Passed_for_review chỉ cho phép đánh giá thủ công, không tự bật mặc định. Mã thoát 0/1/2 tương ứng đạt bước đánh giá / không đạt / thiếu bằng chứng.

## Windows
Tạo hai manifest dựa trên examples/recognition_suite_demo.json với cùng nguồn, SRT chuẩn và cấu hình. Với OCR/Hybrid chỉ thay ocr_profile từ smart_hybrid sang foreground. Với Batch chỉ thay mode adaptive sang batch, tránh recall mở rộng làm chuyển Speech-First. Dùng thư mục kết quả mới.

```powershell
.\BENCHMARK_SUITE.bat run D:\test\base.json D:\test\base
.\BENCHMARK_SUITE.bat run D:\test\candidate.json D:\test\candidate
.\BENCHMARK_SUITE.bat compare D:\test\base\suite.json D:\test\candidate\suite.json --compare-foreground
```
Với Batch thay cờ cuối bằng --compare-batch. Không kết hợp hai cờ. Kiểm tra model phụ trợ, Tesseract traineddata, phần cứng và tải nền thủ công; các báo cáo cũ có thể thiếu bằng chứng. Thử nghiệm cùng model và engine; dữ liệu đại diện phải có nhãn chuẩn đáng tin cậy.

## Tồn đọng
Foreground chưa chứng minh tăng tốc; Batch chưa chạy model thật; Hybrid chưa nghiệm thu đầy đủ với model thật. Không thay đổi thuật toán fusion hoặc bật các chế độ thử nghiệm. Chưa nghiệm thu GUI Windows, Portable, toàn suite, phân vai, worker/cache thống nhất, timecode toàn hệ thống, tự nhiên TTS, PDF đa cột, adaptive chunk, proxy và phục hồi hình ảnh nâng cao.
