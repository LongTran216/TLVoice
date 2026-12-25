# VNVoice – tối ưu GPU GeForce 940MX

## Chính sách theo từng engine

- **ASR / faster-whisper:** đã có lựa chọn `VNVOICE_ASR_DEVICE=auto|cpu|cuda` trong `region_model_cache`. Auto chỉ dùng CUDA khi CTranslate2 liệt kê thiết bị; lỗi nạp CUDA tự rơi về CPU. Với 940MX, driver/CUDA/cuDNN có thể không tương thích bản CTranslate2 mới, vì vậy hãy giữ `auto` trước.
- **OCR / RapidOCR:** bổ sung `VNVOICE_OCR_DEVICE=auto|cpu|cuda`. Mặc định `auto` giữ CPU vì nhiều bản ONNX Runtime trên Windows không có CUDAExecutionProvider; chỉ đặt `cuda` khi chẩn đoán xác nhận provider tồn tại. Tesseract vẫn chạy CPU.
- **TTS / VieNeu:** giữ ONNX CPU theo thiết kế hiện tại. Chuyển sang CUDA trên GPU VRAM thấp có thể tranh VRAM với ASR/OCR và không được SDK/backend hiện tại xác nhận.
- **Video:** `production_runtime.encoder_candidates()` đã thử encoder phần cứng bằng encode kiểm chứng (bao gồm NVENC), sau đó fallback libx264. 940MX có thể không hỗ trợ NVENC; không ép NVENC nếu bài thử thất bại.
- **Các mô hình ONNX khác:** chỉ dùng CUDA khi engine cụ thể cấu hình provider tương ứng; không thay đổi toàn cục provider vì có thể gây lỗi hoặc tăng VRAM.

## Kiểm tra máy thật

Chạy `DIAGNOSE_GPU.bat`. Kết quả liệt kê NVIDIA driver, CTranslate2 CUDA, ONNX Runtime providers, OpenCV CUDA và FFmpeg NVENC. Không tải hoặc cài CUDA/cuDNN tự động.

## Biến môi trường (tuỳ chọn)

```bat
set VNVOICE_ASR_DEVICE=auto
set VNVOICE_OCR_DEVICE=auto
```

Chỉ thử `VNVOICE_OCR_DEVICE=cuda` khi `onnxruntime_providers` có `CUDAExecutionProvider`. Nếu có lỗi khởi tạo, đặt lại `cpu` hoặc `auto`.

## Giới hạn

Không có cách biến 940MX thành GPU AI mạnh; lợi ích thực tế phụ thuộc phiên bản GPU (DDR3/GDDR5), VRAM, CPU, driver và model. 940MX thường phù hợp tăng tốc encode video hoặc một số inference nhỏ hơn là chạy đồng thời nhiều mô hình lớn. TTS hiện giữ CPU để ổn định và bảo toàn chất lượng.
