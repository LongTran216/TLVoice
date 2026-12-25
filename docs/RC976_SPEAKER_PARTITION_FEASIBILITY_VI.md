# RC976 – Kiểm chứng tính khả thi tách nhóm người nói

Nền RC975. Trong chế độ thử nghiệm tách nhóm, theo dõi các thành phần complete-link ngay khi có embedding mới. Dừng khi một mẫu kết nối không nhất quán với thành phần cũ, khi số nhóm đơn lẻ vượt số mẫu còn lại, hoặc khi chỉ có một nhóm và còn dưới hai mẫu. Các điều kiện này là điều kiện cần của phân hoạch hợp lệ; vẫn giữ kiểm tra đầy đủ cuối cùng, ngưỡng và ngân sách cũ. Không bật thử nghiệm mặc định.

Kiểm thử giả lập: bốn mẫu đồng nhất hoặc ba mẫu độc lập và một mẫu còn lại chỉ cần ba lượt thay vì bốn; trường hợp sáu mẫu với ngưỡng tùy chỉnh và cạnh không bắc cầu dừng ở ba. Trường hợp hai nhóm hợp lệ vẫn cần cả bốn mẫu. Không phải benchmark ONNX thật. Hồi quy chọn lọc 367 đạt, 2 bỏ qua, xem reports/rc976_regression.log. Chưa nghiệm thu Windows, Qt, DER, toàn bộ suite hoặc model thật. Không thêm phụ thuộc/model.
