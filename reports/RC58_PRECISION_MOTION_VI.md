# RC58 — Precision Timing & Motion

Nền tảng RC57. Không thêm phụ thuộc hoặc model bắt buộc. Hiệu ứng mặc định bật, có thể tắt ngay tại Cài đặt → Hiệu ứng động, lưu để ghi nhớ. Chỉ một hoạt ảnh ngắn hoạt động mỗi thời điểm, vẽ trên nút/tab/điều hướng, không làm mờ toàn trang hay video. Không cam kết hỗ trợ nút tạo động sau khởi tạo.

ASR: dữ liệu word timestamp không đầy đủ hoặc thứ tự đầu/cuối không nhất quán không còn được dùng để dịch mốc cả câu. Test cũ về timestamp hỏng được cập nhật có chủ đích: giữ mốc câu gốc thay vì chọn một phần timestamp. OCR: yêu cầu hai quan sát liên tiếp mỗi phía của ranh giới, có thể giữ nguyên nhiều mốc hơn nếu bằng chứng thiếu. Không cam kết tăng độ chính xác tuyệt đối khi chưa benchmark trên video thực. Checkpoint tinh chỉnh OCR đổi v3; checkpoint theo phiên bản có thể cần chạy lại.

Kiểm thử chọn lọc: 73 đạt, 2 bỏ qua. Môi trường Linux không có PySide6 hoặc model AI; kiểm thử Qt offscreen bị bỏ qua. Chưa đo FPS, RAM hoặc độ chính xác inference trên Windows. Tồn đọng: phân vai, TTS, scheduler động, tái cấu trúc GUI và DPI, benchmark RTF/FPS; tiếp tục theo lộ trình, không đánh dấu hoàn thành.
