# RC624 – Vietnamese Pronunciation Workflow

- Khôi phục phiên video lưu/đọc checkbox Cách đọc tiếng Việt; phiên cũ thiếu trường sử dụng False. Dữ liệu sai kiểu bị từ chối theo cơ chế backup có sẵn.
- Hộp thoại cấu hình sản xuất tự động và hàng loạt có tùy chọn cách đọc tiếng Việt, mặc định lấy từ workspace nếu có, người dùng có thể thay đổi trước khi lưu hàng đợi. Tùy chọn chỉ có hiệu lực khi lồng tiếng. Tóm tắt quy trình tự động hiển thị khi bật.
- Production truyền tùy chọn vào worker lồng tiếng hiện có. Định danh batch/production chứa phiên bản chính sách phát âm khi bật; bỏ trường mới khi tắt hoặc không lồng tiếng để giữ tương thích checkpoint cũ. Không sửa phụ đề gốc.
- 202 kiểm thử chọn lọc đạt (17,11 giây), gồm FFmpeg thật và TTS giả lập. Không có model mới hoặc thư viện mới. Chưa kiểm thử GUI Windows, VieNeu/Whisper thật hoặc toàn bộ test suite.
- Chưa thay đổi thuật toán phân đoạn, phát âm, nhịp điệu, cache thử nghiệm hoặc INT8; không tuyên bố tăng tốc suy luận.
