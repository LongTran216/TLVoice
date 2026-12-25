# RC177 — Production Acceptance & System Completion

Mục đích: nghiệm thu trung thực theo từng phạm vi, không chuyển các chế độ thử nghiệm sang mặc định.

## Cải tiến
- Kiểm tra cấu hình Batch không phát sinh KeyError khi thiếu trường tùy chọn; từ chối ROI sai kiểu/kích thước.
- Batch dịch Gemini mới phải có API key trước khi tạo thư mục dự án hoặc chạy nhận dạng. Dự án đã có checkpoint vẫn đi qua cơ chế kiểm tra và dùng lại hiện hành; nếu phải dịch lại sẽ kiểm tra key tại bước dịch.
- Hai đường benchmark thêm cờ CREATE_NO_WINDOW trên Windows; tránh bật console trong ứng dụng.
- Không nhân bản thư mục FFmpeg trong PATH khi gọi configure_ffmpeg nhiều lần. Báo cáo môi trường không còn yêu cầu sklearn/speechbrain đã loại khỏi luồng Sherpa hiện hành.
- Đồng nhất tên ứng viên Portable RC177 giữa PyInstaller, launcher, trình xác minh và ZIP; audit legacy phân biệt inventory với nghiệm thu offline.
- Cập nhật các kiểm thử lịch sử theo hợp đồng hiện hành: dịch Gemini online (không khôi phục dịch offline), bố cục video thu gọn, nút phục hồi phiên. Cập nhật smoke GUI theo bố cục mới; chưa chạy được GUI ở môi trường xây dựng.

## Nghiệm thu trên Windows 11
Từ thư mục VNVoice đã cài đặt, mở PowerShell. Dùng thư mục báo cáo mới mỗi lần (không ghi đè kết quả cũ).

```powershell
.\VERIFY_PRODUCTION.bat --output reports\acceptance-rc177 --tests
```

Nếu đã cài đủ model, chuẩn bị WAV giọng nói thật có ít nhất vài giây lời nói, rồi chạy:

```powershell
.\VERIFY_PRODUCTION.bat --output reports\acceptance-models-rc177 --tests --models --speech "D:\Test\speech.wav" --model small
```

`--models` chạy lần lượt VieNeu-TTS ONNX, Faster-Whisper CPU INT8 từ model cục bộ, Sherpa-ONNX. ASR/Sherpa dùng tối đa 30 giây đầu của nguồn. Không tải model trong các đường Whisper/Sherpa; VieNeu dùng SDK hiện hành với cờ offline. Để nghiệm thu offline thực sự, ngắt Internet trước khi chạy. Các cờ môi trường không phải cơ chế chặn mạng tuyệt đối. `--timeout 900` mặc định là giây cho mỗi probe; có thể chỉnh nếu CPU chậm. Báo cáo `acceptance.json` và log riêng từng probe; exit 0 chỉ nếu tất cả probe đạt, 2 khi còn thiếu hoặc không đạt. Chạy không có `--models`/`--tests` là kiểm tra một phần. Timeout cố gắng dừng cây tiến trình; không dừng tiến trình không thuộc probe.

Các probe không chứng nhận CER/DER, chất lượng đọc, DPI vật lý, tốc độ thực tế hay gói Portable đóng băng; cần bộ dữ liệu chuẩn và thử trên máy đích. Nên kiểm tra thêm `VERIFY_DPI.bat`, `VERIFY_WORKSPACE.bat`, và chạy toàn bộ các tác vụ với mạng ngắt khi đánh giá ứng viên Portable.

## Tồn đọng giữ nguyên
Batch ASR, Foreground OCR, Hybrid, phân vai Sherpa, Natural Dubbing, Adaptive Chunk Planning và Content Cache cần nghiệm thu model thật/benchmark nguồn thực. Proxy Timeline Switching, Audiobook Timeline, worker isolation và cache xuyên tiến trình chưa hoàn thành. Phục hồi nền phức tạp, GUI Windows và Portable Offline vẫn chưa được nghiệm thu. Không đổi mặc định các thuật toán thử nghiệm.
