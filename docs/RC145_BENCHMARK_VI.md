# Đo hiệu suất nhận dạng thực tế RC145
Chuẩn bị video và SRT nguyên ngữ đã nghe/kiểm tra thủ công trên cùng nguồn. Không lấy bản dịch làm chuẩn. Cài model Whisper offline bằng quy trình hiện có. Mở PowerShell trong VNVoice.

```powershell
.\BENCHMARK_RECOGNITION.bat run "D:\test\clip.mp4" "D:\test\reference.srt" "D:\test\rc145" --model large-v3-turbo --language zh --mode adaptive --alignment precise --recall
```

Chạy chính harness RC145 trên RC144 (đường dẫn minh họa, thay bằng thư mục thật; RC144 phải được cài đặt trước):

```powershell
$env:VNVOICE_BENCHMARK_ROOT = 'D:\VNVoice_RC144\VNVoice'
& "$env:VNVOICE_BENCHMARK_ROOT\.venv\Scripts\python.exe" .\scripts\benchmark_recognition.py run "D:\test\clip.mp4" "D:\test\reference.srt" "D:\test\rc144" --model large-v3-turbo --language zh --mode adaptive --alignment precise --recall
Remove-Item Env:VNVOICE_BENCHMARK_ROOT
.\BENCHMARK_RECOGNITION.bat compare "D:\test\rc144\report.json" "D:\test\rc145\report.json"
```

Thêm `--method hybrid --roi 0.08 0.70 0.84 0.29 --ocr-language chi_sim+eng --ocr-profile adaptive` để chạy Hybrid, hoặc `--method ocr` cùng ROI để chạy OCR. ROI là x,y,rộng,cao theo tỷ lệ hình; cần chỉnh theo video. Mỗi lần chọn thư mục kết quả chưa tồn tại. Hybrid benchmark chấm kết quả tự động trước khi người dùng duyệt sửa. Model chính Whisper được băm SHA256; model phụ, Tesseract/FFmpeg, CPU và điều kiện tải nền phải do người dùng giữ giống nhau. Chạy mỗi phiên bản ít nhất 3 lần với thư mục riêng, trên các clip thoại rõ/nhạc nền/giọng nhỏ/phụ đề cứng/nhiều người nói. Không so sánh các cấu hình khác nhau như cùng một thử nghiệm A/B. Mã thoát compare: 0 đạt các điều kiện chất lượng của clip, 1 suy giảm, 2 thiếu bằng chứng thời gian. Không đồng nghĩa nghiệm thu toàn bộ phần mềm.
