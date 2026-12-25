# RC159 – Tùy chọn giọng lồng tiếng độc lập

Trong **Lồng tiếng và đồng bộ**, tick **Sử dụng giọng phân vai**:
- Bật: ưu tiên giọng gán cho từng vai, vai chưa gán dùng Giọng đọc chung. Giữ chế độ cảm xúc hiện có nếu được bật.
- Tắt: mọi câu dùng Giọng đọc chung, không dùng biến thể cảm xúc; bám nhịp/cường độ vẫn có thể bật. Không xóa nhãn, binding, khóa hay hồ sơ phân vai.
- Sau khi tạo bản phân vai, bỏ tick, chọn giọng chung và tạo lần nữa. Tên tự động có `Dub_phan_vai` hoặc `Dub_mot_giong`, giữ tên nguồn; file cũ không ghi đè.
- Bật tick lại để dùng các vai cũ; không cần nhận diện người nói lần nữa. Tùy chọn lưu trong thiết lập giao diện.
- Đo thời lượng và tạo lại từng câu dùng cùng chính sách. Cache theo nội dung, giọng thực tế, tốc độ và mẫu tham chiếu nên không dùng nhầm giọng. Tác vụ đang chạy giữ snapshot; thay đổi cấu hình khiến kết quả cũ không tự gắn vào dự án.
- Hộp cấu hình Xử lý tự động/hàng loạt có tick riêng. Có thể bật nhận diện người nói và tắt giọng phân vai. Cấu hình hàng đợi cũ mặc định giữ cách hoạt động cũ. Cấu hình batch và giao diện lồng tiếng thủ công độc lập.

Tự gán giọng: vai không còn hoạt động không chiếm lượt phân bổ, nhưng binding cũ vẫn giữ. Không thay đổi model phân vai hoặc ngưỡng nhận diện.

Kiểm thử xem reports/RC159_VALIDATION.md. Chưa chạy model thật, GUI Windows hoặc toàn bộ test suite. Các tồn đọng RC158 như duration-aware translation, selective forced alignment, unified evidence cache, worker isolation vẫn chưa hoàn thành.
