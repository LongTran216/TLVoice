# RC59 — Intelligent Speaker Director

Phạm vi: đồng nhất chính sách phân vai GUI/batch, audit JSON từng câu, lọc khoảng chồng lấn nhanh hơn, gợi ý giọng theo tag không mâu thuẫn. Không đổi model Sherpa hay ONNX phân loại. Batch dùng pitch, GUI có thể dùng classifier ONNX. Không bảo đảm tăng độ chính xác thực tế nếu chưa đo trên dữ liệu gán nhãn. Dự án batch có phân vai dùng khóa mới, có thể phải chạy lại từ đầu. Không thêm thư viện. Hủy phân tích pitch giữa các mẫu, không ngắt FFmpeg đang chạy (timeout 45s). 

Kiểm thử chọn lọc: 67 passed, 2 skipped. Chưa chạy inference model hoặc GUI Windows.

Microbenchmark Linux, dữ liệu giả lập các khoảng không chồng lấn, 4 người nói, một lần chạy: 1000 khoảng: cũ 51.93 ms, mới 1.19 ms; 4000 khoảng: cũ 831.76 ms, mới 6.49 ms. Kết quả lọc giống nhau. Không phải tốc độ toàn pipeline.
