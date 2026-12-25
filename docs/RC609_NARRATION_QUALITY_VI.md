# RC609 – Intelligent Narration Quality

## Thay đổi
- Chế độ đọc đơn vị đo tiếng Việt (tùy chọn hiện có): nhận khoảng trắng thường, tab, NBSP và narrow NBSP giữa số nguyên và đơn vị; giữ nguyên biểu thức có dấu hiệu khoảng giá trị, phân số, toán tử, đơn vị ghép hoặc nhóm chữ số. Đây là quy tắc bảo thủ, không phải bộ phân tích ngôn ngữ/toán hoàn chỉnh. Không tự động mở rộng ngày tháng, tên riêng hoặc số thập phân. Không thay đổi engine chuẩn hay bật tùy chọn mới.
- Sàng lọc đọc truyện/văn bản dài khi yêu cầu kiểm tra: thêm kiểm tra peak và mẫu không hữu hạn bằng đường đọc streaming sẵn có. Peak dưới -80 dBFS được đánh dấu gần im lặng. Kiểm chứng ASR chọn lọc bỏ qua đoạn tín hiệu không sử dụng được và báo rõ `asr_skipped_unusable`, không coi đã kiểm chứng thành công. Không tự sửa hay xóa audio. Các đoạn có dấu hiệu thời lượng bất thường nhưng tín hiệu hợp lệ vẫn được chuyển tới ASR.
- Đổi chính sách semantic-v2 và narration-quality-v2 để tránh sử dụng kết quả theo quy tắc cũ. Checkpoint semantic/pronunciation có thể cần tạo lại; file cũ không bị xóa. Export audiobook có review sẽ dùng định danh mới; raw checkpoint không thay đổi nếu không sử dụng semantic/pronunciation.

## Kiểm chứng
238 kiểm thử chọn lọc đạt, 10.78 giây, gồm 15 trường hợp kiểm thử mới. WAV tổng hợp xác nhận đoạn im lặng có thời lượng bình thường được phát hiện và không chuyển tới ASR; đoạn quá ngắn nhưng có tín hiệu vẫn được chuyển tới ASR. Chi phí quét PCM tăng khi kiểm tra; chưa đo tốc độ thực tế. Không có benchmark VieNeu/Whisper thật, nghiệm thu GUI Windows 11 hoặc hồi quy toàn hệ thống. FP32 vẫn mặc định, INT8 và cache thử nghiệm không được thăng cấp. Không yêu cầu tải thêm model.
