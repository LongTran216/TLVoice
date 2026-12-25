# VNVoice RC3 – Tối ưu hiệu năng thực tế

## Thay đổi đã thực hiện

- Sửa lựa chọn backend ASR: kiểm tra `ctranslate2.get_supported_compute_types('cuda')` thay vì chỉ dựa vào số thiết bị CUDA.
- `auto` ưu tiên CPU/int8 nếu GPU chỉ công bố `float32`, tránh khởi tạo CUDA bằng `int8_float16` không được hỗ trợ trên máy 940MX mục tiêu.
- Cho phép cấu hình `VNVOICE_ASR_DEVICE=cuda` dùng `float32` nếu đó là compute type duy nhất được công bố; đây là lựa chọn thử nghiệm có chủ đích, không phải mặc định.
- Bổ sung báo cáo compute types, VRAM used/total, ASR backend được chọn và OCR backend thực tế.
- Thêm hướng dẫn benchmark trên máy Windows đích và script `DIAG_PERFORMANCE_940MX.bat`.

## Kết quả kiểm thử

- `tests/test_rc3_mobile_gpu_policy.py`, `tests/test_gpu_runtime.py`, `tests/test_rc161_tts_memory.py`, `tests/test_rc600_cache_lifecycle.py`, `tests/test_rc613_incremental_tts.py`, `tests/test_rc795_media_recovery.py`: **31 passed**.
- `py_compile` cho `region_model_cache.py` và `gpu_runtime.py`: đạt.
- Không chạy inference model, CUDA, OCR thật hoặc NVENC trên laptop đích trong môi trường đóng gói.

## Không tuyên bố

RC3 chưa chứng minh tốc độ tăng trên máy người dùng. Các pipeline TTS/OCR/video vẫn giữ chính sách CPU an toàn hiện có; không bật GPU bằng suy đoán. Benchmark thật cần chạy trên laptop Windows 940MX bằng cùng dữ liệu đầu vào.
