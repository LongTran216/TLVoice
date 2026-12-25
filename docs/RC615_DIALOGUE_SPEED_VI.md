# RC615 – Dialogue Speed Reuse

Khi lồng tiếng có checkpoint và đã xuất ở tốc độ 1.0, các lần xuất tốc độ khác có thể dùng WAV PCM 24 kHz mono đã chuẩn hóa thay vì gọi TTS. Điều kiện: HF_HUB_OFFLINE=1, hồ sơ model cục bộ xác thực, nội dung và giọng khớp, WAV hợp lệ, không yêu cầu tạo lại hoặc phục hồi chất lượng, không có override riêng ở tốc độ liên quan. Tốc độ đã có checkpoint riêng tiếp tục được ưu tiên. Không cần bật cache dùng chung thử nghiệm. Chỉ số unity_speed_reuses trong timing report.

Không tạo checkpoint 1.0 mới từ lần xuất tốc độ khác; không tự chuyển bản override giữa các tốc độ. Nếu nguồn bị thay đổi giữa các bước, dừng thay vì dùng kết quả không chắc chắn. WAV 1.0 đã chuẩn hóa nên thứ tự resample/tempo có thể khác so với đường tạo mới, chưa đối chứng nghe bằng VieNeu thật. Model profile là hồ sơ inventory cục bộ, không phải hash đầy đủ trọng số. Không thay đổi engine, không thêm thư viện/model. Không bật INT8 hoặc cache thử nghiệm mặc định.

Kiểm thử: 77 passed, bao gồm 6 test mới và FFmpeg thực tế với TTS giả lập. Chưa kiểm thử VieNeu/Whisper thật, GUI Windows hoặc hồi quy toàn bộ. Xem reports/rc615_selected_tests.log.
