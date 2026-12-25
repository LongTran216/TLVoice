# RC224 – Voice Library & TTS Workspace

- Clone & Thư viện → Thư viện giọng: mỗi mục có trạng thái nguồn, thống kê, chọn nhiều mục; gỡ mục mất nguồn đã chọn hoặc tất cả mục mất nguồn, yêu cầu xác nhận. Kiểm tra lại ID/tên/đường dẫn và trạng thái dưới giao dịch SQLite; không xóa file. Mục không truy cập được bị bỏ qua. Dự án cũ có thể cần gán lại giọng. Quét lại để cập nhật nguồn ngoài thư mục quản lý. Đồng bộ vẫn có thể sửa đường dẫn theo tên file; cần nghe kiểm chứng.
- Sách & Tài liệu: bỏ tab Phụ đề transcript riêng, giữ tài liệu, phụ đề video và các API cũ.
- Tạo giọng: tooltip tốc độ hậu kỳ, kích thước đoạn, dự án, đầu ra, thử lại ASR; hướng dẫn nghe thử ở tốc độ gốc. Kiểm chứng ASR là nghi vấn, không kết luận sai phát âm.
- TTS timing: từ chối thời lượng đích và mốc bắt đầu không hữu hạn; không đổi thuật toán căn khớp.
- Kiểm thử chọn lọc: 82 đạt. Chưa kiểm thử GUI Windows/PySide6, model thật, toàn bộ suite. Chưa hoàn thiện đồng bộ TTS nâng cao RC224. Không có thư viện bắt buộc mới.
