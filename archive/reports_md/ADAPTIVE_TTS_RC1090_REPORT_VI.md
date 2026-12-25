# VNVoice RC1090 – Adaptive TTS / 8 GB RAM / GeForce 940MX

## Nền tảng
- Nguồn: VNVoice RC1089 Performance 940MX RC4 Completed.
- Engine TTS tích hợp duy nhất: VieNeu-TTS ONNX/CPU.
- Mục tiêu cấu hình: RAM 8 GB, GeForce 940MX 4 GB DDR3.
- Chính sách: TTS Adaptive, RAM Balanced, model cache Balanced.

## Thay đổi
- `src/vnvoice/tts_memory.py`: thêm ngưỡng admission thích ứng theo tổng RAM. Với 8 GB, ngưỡng RAM khả dụng là 1 GiB khi model đã nạp và 2 GiB khi nạp mới. Khi không đọc được tổng RAM, giữ ngưỡng fallback đã kiểm toán 768 MiB/2 GiB.
- `src/vnvoice/model_lease_policy.py`: cache TTS cân bằng trên tier 8 GB; thu hồi ngay dưới 2.5 GiB RAM khả dụng, giữ 15 giây ở vùng 2.5–3.5 GiB, và 20–30 giây khi trên 3.5 GiB. Cache vẫn được quản lý ở ranh giới an toàn bằng MODEL_LOCK.
- `src/vnvoice/main.py`: cập nhật mô tả chính sách trong phần Hiệu năng CPU.
- Phiên bản package: `18.0.268rc1090`.
- Bổ sung `tests/test_rc1090_adaptive_tts_8gb.py`.

## Bảo toàn chất lượng và tương thích
- Không đổi engine, backend ONNX/CPU, precision, sample rate, tốc độ phát, normalization hay xử lý âm thanh.
- Không tự chuyển TTS sang CUDA; 940MX không được xem là lý do để chuyển backend.
- Giữ nguyên checkpoint/resume và nguyên tắc không replay tác vụ không đủ điều kiện.
- Không xóa model, voice reference, checkpoint hoặc dữ liệu người dùng.

## Kiểm thử
- `compileall` cho `src` và test mới: PASS.
- Nhóm kiểm thử TTS/RAM/cache liên quan: **42 passed**.
- Full `pytest -q`: đã chạy hai lần nhưng vượt giới hạn thời gian thực thi của môi trường (lần 1: 120 giây; lần 2: 600 giây). Không có kết quả tổng thể và không được ghi nhận là PASS.
- Chưa benchmark trực tiếp trên Dell Vostro 5568 / 8 GB / GeForce 940MX; chưa xác nhận cold/warm latency, peak RSS, VRAM hoặc chất lượng giọng trên máy đích.

## Giới hạn phát hành
Đây là gói mã nguồn đã được chỉnh sửa và kiểm thử có mục tiêu. Không tuyên bố đã xác minh hiệu năng phần cứng thực tế hoặc toàn bộ test suite. Trước khi dùng sản xuất, cần chạy benchmark cold/warm trên máy đích và chạy toàn bộ test suite trong môi trường không giới hạn thời gian.
