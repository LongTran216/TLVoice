# RC4 – Hướng dẫn xử lý cảnh báo Qt và thư viện tùy chọn

## Cảnh báo Qt

RC4 phân loại thông điệp theo mức Qt:

- Debug → DEBUG
- Info → INFO (riêng banner phiên bản Multimedia được hạ DEBUG)
- Warning → WARNING
- Critical → ERROR
- Fatal → CRITICAL

Một ngoại lệ chính xác được hạ xuống DEBUG: thông báo Windows về việc timer precise được downgrade sang coarse. Đây là thông báo mới của Qt 6.12.1; timer fallback vốn đã là hành vi dự phòng của Qt. Những cảnh báo Qt khác không bị lọc.

Không đặt `timeBeginPeriod`, không thay đổi timer resolution toàn hệ thống và không ép tất cả timer thành coarse. Điều này tránh tác động phụ đến pin, âm thanh/video và các callback cần độ chính xác cao.

## Thư viện tùy chọn

| Nhóm | Module cần có | Lệnh cài |
|---|---|---|
| ASR offline | `faster_whisper`, `ctranslate2` | `uv sync --extra subtitle_offline` |
| OCR | `cv2`, `PIL`, `pytesseract`, `pdf2image` | `uv sync --extra ocr` |
| VieNeu TTS tùy chọn | `vieneu` | `uv sync --extra tts_vieneu` |

Dùng `scripts/INSTALL_PERFORMANCE_EXTRAS_940MX.bat` để cài cả ba nhóm có hỏi xác nhận. Chạy `scripts/DIAG_PERFORMANCE_940MX.bat` để xem trạng thái sau cài đặt.

Cài `opencv-python` không có nghĩa OpenCV CUDA được bật. Trên cấu hình mục tiêu, ONNX Runtime vẫn cần công bố `CUDAExecutionProvider` mới được coi là có đường CUDA cho OCR.
