# RC966 – Tái sử dụng căn tốc độ với checkpoint

Khi cache chính xác chưa có, dùng lại kết quả biến đổi trong phiên nếu nguồn PCM và tốc độ trùng nhau, toàn bộ số mẫu vừa khoảng đích, FFmpeg và WAV không thay đổi. Vẫn lưu khóa cache riêng theo capacity/limit, giữ quy trình kiểm tra checksum và snapshot khi đọc. Không chia sẻ kết quả cần tăng tốc bổ sung. Không thay đổi model hay tham số suy luận.

Kiểm thử: 89 bài chọn lọc đạt, gồm 4 trường hợp mới (duyệt, xuất, vùng nhỏ hơn, dữ liệu thay đổi). Benchmark FFmpeg trên 20 câu lặp, âm thanh tổng hợp: RC965 20 lượt 2.5476s, RC966 1 lượt 0.3039s; SHA256 WAV giống nhau. Một lần đo mỗi bản, không phải benchmark TTS thật. Xem reports/rc966_benchmark.py và log. Chạy từ thư mục dự án bằng PYTHONPATH=src trên Linux hoặc đặt $env:PYTHONPATH='src' trên PowerShell.

Không cần model mới. Chưa nghiệm thu Windows/Qt/DPI, RAM toàn ứng dụng, toàn suite hay VieNeu-TTS thật. Không thay đổi checkpoint namespace; vẫn sao chép WAV riêng cho từng khóa, không giảm dung lượng đĩa checkpoint.
