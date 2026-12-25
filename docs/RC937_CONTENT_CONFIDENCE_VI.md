# RC937 – Đánh giá độ tin cậy giả thuyết phục hồi
- Bảo toàn chứng cứ từng từ hợp lệ khi chuyển timecode về nguồn. Không tạo mới timecode từ xác suất.
- Bộ chọn phục hồi chỉ ưu tiên giả thuyết khác nội dung có cùng khoảng timecode hiển thị nếu cả hai có danh sách từ hợp lệ; xác suất nhỏ nhất của giả thuyết mới >= 0,90, giả thuyết cũ <= 0,65, chênh >= 0,25. Đây là ngưỡng kỹ thuật bảo thủ chưa hiệu chỉnh bằng corpus thực tế.
- Vẫn ghi nhận xung đột cần nghe đối chiếu. Không sửa phụ đề đã chấp nhận, không nối/cắt lời, không tăng ngân sách ASR. Thiếu chứng cứ hoặc khác timecode thì giữ phương án cũ.
- Kiểm thử trực tiếp và hồi quy chọn lọc: 459 đạt. Một kiểm thử tích hợp ban đầu thất bại do project_row loại bỏ danh sách từ; đã sửa và kiểm thử lại.
- Chưa đo WER/CER, ASR thật, toàn bộ suite, Windows/DPI. Chưa triển khai đồng thuận đa nguồn, xử lý nhiều người nói chồng nhau hoặc nhận dạng lại vùng xung đột. Không cần model mới. ZIP mã nguồn, không kèm runtime/models.
