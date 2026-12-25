# RC289 – Efficient Model Lease

Giảm khởi tạo/hủy Timer khi tái sử dụng Whisper và RapidOCR. Một timer đang chờ cho mỗi cache; cập nhật mốc dùng cuối, khi timer chạy kiểm tra RAM, profile và thời gian idle, nếu còn hạn thì đặt lại theo thời gian còn lại. Giữ khóa MODEL_LOCK và token generation chống callback cũ. TTL 90 giây, ngưỡng giữ model 5 GiB không đổi.

Kiểm thử đồng hồ giả lập: 1001 touch trong 80 giây chỉ tạo 1 timer thay vì 1001; tại 90.1 giây lập lịch lại, giải phóng sau 90 giây idle. Không phải benchmark thời gian ASR.

Hồi quy: 51 + 71 = 122 passed; 4 test mới. Lượt đầu 1 lỗi do nhánh touch Whisper chưa được sửa, đã sửa và chạy lại đạt. Startup scope 0 unresolved globals, compileall đạt. Ba module dubbing/autonomous/production_emotion giống từng byte RC282. Không đổi main.py, typography hay model inference. Không thêm dependency. Chưa chạy full suite, Qt Windows, model thật hoặc build portable.
