# RC157 validation
- Python 3.13.5/Linux; FFmpeg thật, tín hiệu PCM tổng hợp; Hybrid test dùng engine mô phỏng.
- 175 passed (hồi quy chọn lọc, gồm RC150–157 và các nhóm dubbing/recovery); không cộng dồn các lần chạy.
- Trường hợp 2230 ms/600 ms với khoảng trống lân cận: review và render cùng lịch, giới hạn 3×, đầu ra 57600 mẫu ở 24000 Hz cho video 2400 ms, không đổi cue gốc.
- Trường hợp thiếu thời gian: giữ hành vi từ chối xuất. Kiểm tra an toàn RC155 vẫn đạt.
- Hybrid: xác nhận bằng mô phỏng chỉ gọi Paraformer trên tập con đồng thuận SenseVoice, hoặc không gọi nếu tập rỗng; giữ hai bằng chứng để chấp nhận.
- Chưa chạy toàn bộ bộ test, chưa nghiệm thu Windows/PySide6 và model thật (VieNeu, Whisper, Sherpa, RapidOCR); không có kết luận về tốc độ thực hoặc độ tự nhiên của giọng.
