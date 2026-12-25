# RC965 — Cross-capacity audio fit reuse
Trong phiên không checkpoint, chỉ dùng lại kết quả FFmpeg lần đầu khi cùng chữ ký nguồn, tốc độ yêu cầu và sample rate, chữ ký FFmpeg/đầu ra còn nguyên và toàn bộ frame vừa khung mới. Không dùng kết quả retry phụ thuộc dung lượng. Tối đa 256 mục chỉ mục bổ sung, không lưu thêm WAV. Prosody và trộn track vẫn riêng từng câu. Báo cáo có fit_cross_capacity_reuses.

Benchmark tổng hợp: 20 câu cùng PCM giả lập, 2 giây/câu, bám ngữ điệu, các slot khác nhau, FFmpeg thật. Một lần đo mỗi bản: RC964 20 lượt filter / 2.5759s; RC965 1 lượt / 0.3028s. SHA256 WAV đầu ra giống nhau. Xem reports/rc965_benchmark.py và .log. Không suy rộng sang TTS thật. Chạy PYTHONPATH=src python reports/rc965_benchmark.py trên từng bản.

124 kiểm thử chọn lọc đạt. Chưa kiểm tra toàn bộ suite, Windows/Qt/DPI, RAM thực tế, TTS thật. Không đổi model, checkpoint hoặc mặc định bám ngữ điệu. Cơ chế mới không áp dụng khi có checkpoint.
