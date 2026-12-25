# RC968 — Sparse Audio Mix Peak

Khi chế độ không căn chỉnh cho phép chồng lời thoại, chỉ quét hợp các khoảng PCM đã ghi để tính peak sau trộn. Vùng chưa ghi được khởi tạo bằng 0 ở cả ndarray và memmap. Không dùng peak từng câu thay cho peak tổng, vì tín hiệu có thể triệt tiêu. Giữ nguyên gain, PCM, timecode, checkpoint và quy trình xuất WAV. Báo cáo mix_peak_rescan_frames phản ánh số mẫu thực tế đã quét. Không thay đổi chế độ cấm chồng giọng.

Kiểm thử: reports/rc968_regression.log. Benchmark tổng hợp: reports/rc968_benchmark.py và .log; chạy PYTHONPATH=src python reports/rc968_benchmark.py trên Linux. Không phải benchmark toàn tác vụ hoặc VieNeu thật. Chưa giảm dung lượng checkpoint, chưa nghiệm thu Windows/Qt/DPI hoặc toàn bộ suite.
