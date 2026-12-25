# RC954 – Global Workflow Optimization: Waveform Boundaries

Nguồn RC953. Tối ưu trực tiếp `timeline_media._accumulate_peaks`: xác định biên bin bằng phép chia nguyên, giảm cấp phát mảng chỉ mục theo từng mẫu ở vùng có nhiều mẫu/bin. Giữ đường vector hóa cũ cho bin dày; dùng số nguyên Python khi phép nhân vượt int64. Giữ nguyên đỉnh âm lượng, PCM -32768, bin cuối khi dữ liệu vượt thời lượng, cập nhật từng chunk và hỗ trợ list/ndarray.

Benchmark tổng hợp 4096 mẫu/chunk, 3000 lượt mỗi cấu hình, trung vị 5 lần: xem reports/rc954_waveform_benchmark.log. Tăng tốc 1,39–2,28 lần ở ba cấu hình; cấu hình 4096 bin/4096 mẫu chậm khoảng 1%. Kết quả bằng nhau. Không đo giải mã FFmpeg, GUI hoặc ASR đầu cuối; không suy diễn tăng tốc toàn tác vụ. Không thêm model/phụ thuộc.

30 kiểm thử trực tiếp (gồm hai bài mới, 500 trường hợp ngẫu nhiên mỗi loại container và đối chứng nhiều chunk), 298 hồi quy RC870–909, 65 RC940–954, 73 RC920–939 và RC99. Hai bài mới trùng nhóm trực tiếp và hồi quy: 464 kiểm thử riêng biệt đạt. RC910–919 bị ngắt trước tổng kết, không tính; chưa chạy toàn bộ suite, Windows 11/Python 3.11, Qt/DPI hoặc benchmark ASR thật. Đây là bản ứng viên, không phải nghiệm thu Production toàn diện.
