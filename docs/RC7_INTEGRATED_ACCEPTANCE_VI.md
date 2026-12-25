# RC7 — Nghiệm thu tích hợp

## 1. Video Studio
Bật chế độ Trộn âm thanh gốc + thuyết minh, bật Mixer Pro, chọn video và thuyết minh/nhạc, bật Trộn trực tiếp. Kiểm tra gain, mute, solo, tua, pause, đổi video và nguồn nhạc. Qt phát các nguồn độc lập; đồng bộ theo đồng hồ video mỗi 200 ms, hiệu chỉnh sai lệch >180 ms. Chỉ là nghe trực tiếp gain/mute/solo (gain được giảm chung để tránh vượt thang Qt); không mô phỏng ducking/LUFS/limiter/fade, không bảo đảm sample-accurate. Dùng Nghe thử bản trộn để kiểm tra mastering. Inspector nhóm nội dung và thời gian của câu hiện tại, các chỉnh sửa kiểu/vị trí cũ vẫn giữ. Chưa có Qt runtime trong môi trường xây dựng bản này.

## 2. Theo dõi vùng chữ
Chọn Xóa phụ đề, chế độ vùng theo thời gian (nhiều vùng), kéo vùng vàng bao toàn bộ đường di chuyển chữ, đặt Từ/Đến, nhấn Tự tìm vùng chữ theo thời gian. Chọn ngôn ngữ Tesseract đã cài và bước 0,25–2 giây. Chỉ ghi đè lịch khi xác nhận; xem trước trước khi render. OCR lấy mẫu, chọn nhóm chữ có nhiều từ nhất, padding/quantization và gộp vùng liên tiếp; không cần OpenCV trong tính năng này, không chạy OCR từng frame. Không bảo đảm phát hiện chữ giữa mốc, không phải tracker liên tục; nếu lịch vượt giới hạn 128 nhóm cần chia đoạn. Hỗ trợ hủy, chưa resume riêng.

## 3. Đánh giá độ chính xác
Dùng video/audio thực tế, tạo reference độc lập và prediction từ ứng dụng. Ghép từng câu thủ công, mỗi câu đúng một lần. Câu thiếu đặt `prediction: null`; câu thừa đặt `reference: null`. Các nhãn vai phải được ánh xạ nhất quán trước khi đo. Ví dụ xem docs/ACCEPTANCE_METRICS_VI.md. Chạy:

```
.venv\Scripts\python.exe -m vnvoice.quality_acceptance paired.json --output reports/quality.json
```

CER bao gồm lỗi ở câu thừa/thiếu, thời điểm sớm tối đa và số câu thiếu/thừa; không phải DER, không chứng nhận inference tự động. Cần dùng tập video có nhãn riêng cho OCR, ASR và phân vai; lưu phiên bản model, nguồn, ngôn ngữ, cấu hình và số mẫu cùng báo cáo. Không sử dụng dữ liệu kiểm thử giả làm kết quả chất lượng thực tế.

## 4. Runtime
Mọi TaskWorker GUI đi qua khóa thực thi liên tiến trình và nhật ký SQLite `gui_tasks.sqlite3` tại DATA_DIR. Không lưu tham số tác vụ để tránh lộ API key/nội dung; nhật ký không phải checkpoint replay. Ghi ngân sách CPU/RAM tại lúc chạy, heartbeat, thành công/thất bại/hủy; trạng thái completed là worker trả kết quả, không chứng nhận file xuất hay callback. Các engine vẫn dùng checkpoint riêng. API/CLI/preview QRunnable chưa dùng chung khóa.

## 5. Windows 11 và DPI
Chạy `VERIFY_DPI.bat` sau INSTALL. Kết quả ở reports/dpi_matrix. Đây là mô phỏng Qt scale 100/125/150/200%, không phải chứng nhận native DPI. Trên Windows thật, đặt Display Scale tương ứng, kiểm tra mỗi tab ở 1024x600/1280x720/1920x1080 nếu màn hình cho phép; maximize/restore, chuyển màn hình, kéo splitter, đóng/mở lại, nút title bar, timeline, checkbox, popup, preview và mixer. Ghi ảnh lỗi, cấu hình và trạng thái từng trường hợp. Chỉ đánh dấu đạt sau khi trực tiếp kiểm tra.

## 6. Portable
Trên máy build Windows đã cài thư viện và model, chuẩn bị FFmpeg/FFprobe, Whisper, Sherpa, VieNeu cache, OCR/translation nếu dùng. Chạy `BUILD_PORTABLE.bat -FFmpegBin C:\ffmpeg\bin`. Script PyInstaller onedir đã cập nhật tên bản, module Sherpa/RapidOCR, model path và kiểm tra model cơ bản; không phải portable đã chứng nhận. Đảm bảo cache VieNeu ở models/hf_home và các tài sản cần thiết trước build, kiểm tra license phân phối. Tesseract có thể cần runtime/tessdata trong engines; dịch offline cần runtime/model tương ứng. Dùng máy Windows sạch/VM snapshot, không Python/FFmpeg ngoài bundle, tắt Internet, đổi đường dẫn bundle sang thư mục có dấu và khoảng trắng, chạy exe; thử tạo giọng, clone, ASR, OCR, Sherpa, dịch offline, mixer, render, đóng/mở lại. Kiểm tra không có console ngoài ý muốn và không dựa vào cache máy build. Không dùng Gemini khi offline. Ghi lỗi và log, chỉ phát hành Stable nếu tất cả profile đã chọn đạt.
