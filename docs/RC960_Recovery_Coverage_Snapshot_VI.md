# RC960 – Recovery Coverage Snapshot

Dựa trên RC959. Tái sử dụng truy vấn khoảng còn thiếu trong RecoveryCoverageIndex, khóa gồm phạm vi và ngưỡng tối thiểu. Cache cục bộ mỗi phiên, tối đa 256 mục; mỗi khóa và kết quả tối đa 128 khoảng. Xóa cache khi thêm vùng phụ đề hợp lệ; không lưu PCM hoặc model. Trả danh sách mới tránh sửa cache ngoài ý muốn. Bỏ xếp hạng retry tùy chọn khi không còn đủ ngân sách tối thiểu; luồng xử lý và ghi nhận vùng hoãn vẫn chạy.

Kiểm thử: reports/rc960_direct.log (13), reports/rc960_regression.log (186, bao gồm kiểm thử trùng), reports/rc960_benchmark.log. Benchmark dữ liệu tổng hợp, trung vị 5 lượt, không tính khởi tạo index; không đại diện tốc độ ASR toàn tác vụ. Không thêm model hoặc phụ thuộc. Chưa nghiệm thu Windows, Qt, toàn bộ suite, WER/CER thực tế, lồng tiếng và phân vai.
