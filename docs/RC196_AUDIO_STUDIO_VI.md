# RC196 – Professional Audio Studio

- Audio Mixer đọc tối đa 8 KiB cuối log tiến trình FFmpeg mỗi lần cập nhật, bỏ qua dòng chưa hoàn tất. Không thay đổi bộ lọc hoặc cấu hình mã hóa.
- Kiểm tra mẫu cuối WAV PCM nguồn để phát hiện cắt cụt; xác minh chữ ký metadata nguồn trước khi thay thế đầu ra, cả nhánh chuẩn hóa và không chuẩn hóa. Đây không phải khóa file hoặc kiểm tra hash nội dung toàn bộ.
- Rút gọn nhãn thư viện, engine và thông báo RAM (hai dòng), vẫn giữ cảnh báo chưa nghiệm thu suy luận.
- Không thêm dependency. 116 kiểm thử chọn lọc đạt (24,95 giây), có FFmpeg thật; kiểm thử thay đổi nguồn mô phỏng bằng monkeypatch.
- Tồn đọng: chưa nghiệm thu GUI Windows, VieNeu/ACE-Step thật, chưa benchmark toàn tác vụ, chưa hoàn thiện unified runtime, tự phục hồi worker, Portable worker, waveform và các tồn đọng RC195. Không thay đổi ngưỡng RAM hoặc chất lượng engine.
