# RC994 – Memory-Efficient Acoustic Recovery

Từ RC993: bình phương tại chỗ trên mảng AC riêng tư trong quiet_islands, recovery_view và local_quiet_gain. Áp dụng gain trực tiếp lên bản sao kết quả với hai fade 800 mẫu; không tạo envelope và product toàn vùng. Không đổi ngưỡng, mẫu nguồn hoặc tham số model. Kiểm thử đối chứng float32, vùng dài/ngắn, gain không nguyên, dữ liệu chỉ đọc. Benchmark tổng hợp trong reports/rc994_benchmark.log. 32 kiểm thử trực tiếp, 68 hồi quy chọn lọc (có trùng). Chưa kiểm thử model thật, WER, DER, RSS, Windows/Qt/DPI hoặc toàn suite. Không thêm dependency/model.
