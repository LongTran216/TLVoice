# RC153 – Real Model Acceptance

## Mục đích
Đo hiệu năng và độ chính xác trước khi đổi thuật toán. Không thêm thư viện hay model bắt buộc; không thay thuật toán nhận dạng RC152. Báo cáo GUI có `stage_profile`, với các công đoạn lớn nhất và thời gian chưa phân loại. Không cộng thời gian Whisper lồng trong ASR hoặc Hybrid lần thứ hai.

## 1. Kiểm tra một video trên Windows 11
Mở PowerShell tại thư mục VNVoice của RC153 sau khi chạy INSTALL.bat và cài model mong muốn. Chuẩn bị SRT nguyên ngữ đã kiểm tra thủ công, cùng nguồn và cùng mục tiêu (lời nói hoặc chữ hiển thị). Đổi đường dẫn ví dụ thành đường dẫn thật. Thư mục đầu ra phải chưa tồn tại.

```powershell
.\BENCHMARK_RECOGNITION.bat run "D:\test\clip.mp4" "D:\test\reference.srt" "D:\test\rc153-single" --model medium --language zh --mode adaptive --alignment precise --recall --workspace-policy
```

Thêm `--method hybrid --roi 0.08 0.70 0.84 0.29 --ocr-language chi_sim` cho Hybrid. `--workspace-policy` áp dụng chuẩn hóa mode và chính sách Hybrid từ GUI RC152/RC153; ROI vẫn do người dùng cung cấp; không gồm các hộp thoại, thời gian chờ hàng đợi, checkpoint bền vững, kiểm tra thủ công và các thiết lập GUI khác chưa được đưa vào CLI. Bỏ flag này để thử nghiệm trực tiếp tùy chọn engine. `--method ocr` chỉ chạy OCR, không tải Whisper; dùng `--ocr-profile fast|balanced|adaptive|dynamic|smart_hybrid|precise` để chọn profile, `--ocr-engine rapid` để thử RapidOCR (cần cài model mobile cục bộ đã kiểm checksum bằng INSTALL_RAPIDOCR.bat). Tesseract là mặc định. ROI là tỷ lệ x, y, rộng, cao; phải khớp vị trí thật.

## 2. Chạy nhiều video, so sánh RC152 và RC153
Sao chép `examples/recognition_suite_demo.json` thành manifest của bạn, đổi đường dẫn và ROI. Đường dẫn tương đối tính từ thư mục chứa manifest. Chọn 3 lần lặp; chạy từng suite, không chạy đồng thời. Ví dụ:

```powershell
.\BENCHMARK_SUITE.bat run "D:\test\manifest.json" "D:\test\rc152-suite" --target "D:\VNVoice_RC152\VNVoice"
.\BENCHMARK_SUITE.bat run "D:\test\manifest.json" "D:\test\rc153-suite"
.\BENCHMARK_SUITE.bat compare "D:\test\rc152-suite\suite.json" "D:\test\rc153-suite\suite.json"
```

RC152 phải được cài đặt độc lập, với cùng bản Python, model, thư viện và dữ liệu. `--target` dùng Python trong .venv của bản cũ và cùng harness RC153. Mỗi job chạy một tiến trình mới, tuần tự, với cờ offline Hugging Face; không tái sử dụng checkpoint. Log từng job và `suite.json` ghi tiến độ và trạng thái. Job lỗi không bị coi là hoàn thành. Nếu gián đoạn, kết quả đã có được giữ nhưng suite hiện không tự resume; chạy lại bằng thư mục mới. Không trộn báo cáo RC145 cũ với RC153; dùng cùng harness RC153 cho hai bản. So sánh kiểm tra nội dung nguồn/SRT, cấu hình, môi trường, checksum Whisper và RapidOCR (nếu dùng), số clip/lần lặp và sự nhất quán giữa các lần chạy. Các model phụ, tessdata hệ thống và điều kiện tải nền vẫn phải được xác nhận thủ công.

## 3. Đọc kết quả
- `report.json`: CER chuẩn hóa, độ phủ thời gian, sai lệch timecode trên cặp câu khớp duy nhất, RTF (thời gian xử lý / thời lượng nguồn), thời gian từng công đoạn, RAM process tree theo mẫu 250 ms, RAM hệ thống còn trống, CPU time và số lõi trung bình của tiến trình cha. RAM lấy mẫu có thể bỏ qua đỉnh rất ngắn và RSS cây tiến trình có thể tính trùng vùng chia sẻ; CPU cha không gồm CPU của FFmpeg/Tesseract con. Không suy diễn 0 cho số liệu bị thiếu.
- `prediction.srt`: kết quả tự động trước khi chỉnh sửa; `fusion.json`: bằng chứng Hybrid (nếu có).
- `suite.json`: danh sách job, trạng thái, log liên quan. Lệnh compare cho tốc độ trung vị từng clip, kết quả kiểm tra chất lượng từng lần, chênh lệch RAM đỉnh khi có số liệu. Exit 0 khi các điều kiện chất lượng tương đối đạt, 1 khi suy giảm hoặc suite lỗi, 2 khi thiếu bằng chứng timecode. Đạt tương đối không đồng nghĩa độ chính xác tuyệt đối cao hoặc đủ nghiệm thu phát hành.
- `projects/recognition_reports`: báo cáo GUI tự động sau từng tác vụ, không phải benchmark cold-run, không chứa bản chép lời.

Để tìm nguyên nhân video 3 phút xử lý gần 1 giờ, chạy clip thật với đúng chế độ và gửi `report.json`, `suite.json` (nếu dùng suite), log tương ứng hoặc JSON của tác vụ GUI. Không cần gửi file video nếu chỉ cần tìm điểm nghẽn thời gian; để đo độ chính xác cần phụ đề chuẩn cùng nguồn. Không đưa tệp có nội dung riêng tư lên nơi công cộng.

## 4. Trạng thái nghiệm thu
Có thử nghiệm Tesseract thật trên clip tổng hợp 4 giây, không có benchmark Whisper/Sherpa/RapidOCR thật trên Windows 11. Không kết luận tăng tốc từ clip rất ngắn, đơn giản. RC154 tiếp tục điều phối tài nguyên và profiling với dữ liệu thật; các giới hạn lấy mẫu OCR, suy luận chính và hủy giữa inference từ RC151/RC152 còn tồn tại.
