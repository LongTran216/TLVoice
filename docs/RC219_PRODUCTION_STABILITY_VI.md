# RC219 — Production Stability & Performance

- ProjectLock: từ chối lấy khóa lần hai trên cùng đối tượng mà vẫn giữ handle ban đầu; đóng handle nếu lấy khóa bị gián đoạn.
- Thu hồi TTS: chấp nhận engine không có thuộc tính `_tts`.
- Audiobook: manifest có `files` sai kiểu không còn gây lỗi khi phục hồi; bỏ qua danh sách cũ không hợp lệ, kiểm tra lại theo quy trình hiện có.
- VERIFY_PRODUCTION: thêm probe package_version, không đạt nếu metadata package không tồn tại hoặc khác phiên bản mã nguồn.
- Đồng bộ pyproject, __init__, portable builder/verifier RC219.
- Cập nhật kiểm thử cấu trúc RC101: xác nhận màu viền được truyền vào Preview và style xuất, thay cho cú pháp cuối lời gọi cũ. Lỗi cũ tái hiện trên RC218.

Kiểm thử: 181 passed (11.15s), gồm 4 test RC219. Lượt toàn suite bị ngắt ở khoảng 28%, có một lỗi RC101 đã tái hiện và kiểm tra lại. Không tuyên bố toàn suite đạt. Môi trường Linux/Python 3.13.5; chưa nghiệm thu GUI Windows, EXE, model thật, benchmark RAM/tốc độ. Không thay đổi thuật toán AI, ngưỡng RAM hay hiệu ứng phụ đề. Tự phục hồi RAM, quota toàn hệ thống, khóa cache liên tiến trình và keyframe tùy ý vẫn tồn đọng.
