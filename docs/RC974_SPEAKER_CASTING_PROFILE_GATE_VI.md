# RC974 – Kiểm chứng hồ sơ giọng Nam/Nữ

- Phạm vi: `speaker_casting.analyze_speakers`, phân loại đặc tính âm học theo nhóm người nói, không xác định giới tính cá nhân.
- Bỏ qua kế hoạch không có ít nhất hai khoảng độc lập và tổng thời lượng tiềm năng 2500 ms. Không thay đổi điều kiện chấp nhận hồ sơ.
- Nhãn trái ngược có điểm hữu hạn từ 0.78 đến 1 vẫn ngăn kết luận hồ sơ, ngay cả khi VAD không đủ điều kiện bỏ phiếu tích cực. Không dùng mẫu lỗi timing để xác nhận nhãn. Chính sách bảo thủ có thể tăng tỷ lệ chưa xác định.
- Từ chối kết quả classifier thiếu/thừa dòng hoặc timing thay vì zip bỏ qua dữ liệu.
- Không đổi model, ngưỡng, timecode, thuật toán diarization hoặc phân vai hình ảnh.
- Kiểm thử trực tiếp 19 đạt; hồi quy `PYTHONPATH=src pytest -q tests/*speaker*.py tests/*sherpa*.py tests/test_rc241_voice_evidence.py tests/test_voice_classifier.py`: 267 đạt, 2 bỏ qua. Có kiểm thử trùng giữa hai nhóm. Bảy trường hợp mới. Mô hình giả lập cho các ca mới; chưa đo DER, độ chính xác nhãn Nam/Nữ, tốc độ ONNX thật, RAM, Qt, DPI, Windows 11 hoặc toàn bộ suite.
