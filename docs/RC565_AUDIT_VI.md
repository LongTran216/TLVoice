# RC565 – Intelligent OCR Optimization

## Phạm vi
- `video_ocr.ExactFrameCache`: phát hiện ảnh xám uint8 đồng màu bằng min/max; mở rộng bỏ qua ảnh đồng màu hoàn toàn cho Tesseract balanced khi reader mặc định, không outlined/crosscheck. Không bỏ mẫu thời gian; khóa checkpoint balanced thay đổi để tránh dùng dữ liệu cũ.
- `prefetch`: trả thông tin khóa thực sự đánh giá qua evaluated_keys; thống kê không tính ảnh đồng màu được bỏ qua. Giữ cache có giới hạn.
- Nhánh batch dùng khóa ảnh đã tính thay vì so sánh và sao chép ảnh; foreground nhóm ngắn dùng cùng khóa cho prefetch và đọc. Không thay đổi lấy mẫu hoặc ngưỡng tương đồng ở nhánh khác.
- Không thêm model, phụ thuộc hay tùy chọn giao diện.

## Đối chứng
87 kiểm thử OCR chọn lọc đạt trong lượt trước. Benchmark thật FFmpeg/Tesseract trên clip tổng hợp 12 giây, nền đồng màu thay đổi, hai câu tiếng Anh. Ba lượt mỗi phiên bản: RC564 48 lượt đánh giá ảnh, trung vị 0.6383 s; RC565 10 lượt, trung vị 0.4957 s. 48 mẫu và hai câu đầu ra (nội dung, thời gian, confidence, count, review) giống nhau. Không đồng nghĩa giảm số tiến trình Tesseract 79.2%, vì có batch; không đại diện cho video nền động hoặc tiếng Trung/Vietnamese.

## Tái lập
Trong thư mục VNVoice, PowerShell (môi trường Python hiện hành):
```powershell
$env:PYTHONPATH='src'
python scripts/benchmark_rc565_ocr.py 'D:\video\sample.mp4' --language eng --roi 0 0 1 1 --runs 3
```
Chạy cùng clip, cùng ROI, cùng ngôn ngữ và cùng phiên bản Tesseract/FFmpeg trên hai bản. So sánh JSON. Script không ghi video nguồn.

## Nghiệm thu còn thiếu
Windows 11 CPU-only RAM 16 GB, GUI/DPI, OCR trên video thật có nền động, chữ viền, đa ngôn ngữ, chất lượng ASR/TTS/Sherpa, RAM và thời gian đầu-cuối chưa được nghiệm thu. Chạy VERIFY.bat, VERIFY_GUI.bat, VERIFY_DPI.bat. Không xóa model/cache cũ; không xác nhận hoàn thiện toàn hệ thống.

## Đối chứng bổ sung nền động
Clip testsrc2 6 giây có hai dòng chữ, ROI `(x=0,y=.65,w=1,h=.35)`, FFmpeg/Tesseract thật. Mỗi bản 24 mẫu, 24 lượt đánh giá ảnh, 12 dòng đầu ra giống nhau từng trường. Có nhiều nhận dạng nhầm nền và dòng phụ đề không trọn vẹn ở cả hai bản; chỉ xác nhận parity, không xác nhận chất lượng OCR tốt. Chạy đồng thời với hồi quy nên không dùng thời gian của phép thử này để so sánh tốc độ. Xem `motion_parity` trong JSON benchmark.
