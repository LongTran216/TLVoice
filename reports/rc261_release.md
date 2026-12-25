# RC261 – Intelligent AI Resource Orchestration
Base: RC260. CPU-only, không thêm dependency.
- Classifier kiểm tra SHA-256 và runtime khi khởi tạo; phiên ONNX chỉ nạp ở lần suy luận đầu, không giữ model xuyên tác vụ. Kiểm tra chữ ký tệp trước/sau suy luận và cuối tác vụ stock. Cache trực tiếp có thêm CPU budget và phiên bản chính sách.
- Dùng chung thư mục refinement cho embedding xác minh danh tính và tinh chỉnh cụm. Khóa hiện có gồm hash model, runtime, sample rate, threads, provider và chính xác dtype/shape/hash mẫu. Không ghép kết quả khác cấu hình. Dữ liệu identity cũ không di chuyển; tự tạo lại khi cần.
- Giữ PCM cache RC260 và các chính sách phân vai. Không thay đổi ngưỡng, không thêm tách nhạc nền.
- Kiểm thử chọn lọc: 142 passed in 8.92s, gồm 5 ca RC261; FFmpeg thật, phiên ONNX giả lập. compileall đạt. Chưa hồi quy toàn bộ, chưa nghiệm thu Windows/model thật, chưa đo mức cache hit trên video thật. VAD dùng chung toàn hệ thống và quản lý model xuyên tác vụ chưa hoàn thiện.
