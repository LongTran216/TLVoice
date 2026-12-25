# RC202 – Intelligent Subtitle Director (giai đoạn 1)

- Đường GUI tách câu dùng analyze_review: ưu tiên câu đang chọn; nếu không chọn, kiểm tra toàn bộ. Phân vai trước, chỉ chạy ASR toàn nguồn nếu có câu có bằng chứng nhiều vai không chồng lấn. Câu đã khóa, đã gán vai, karaoke hoặc timecode không phù hợp được bảo vệ.
- Dùng checkpoint ASR hiện có khi bật Resume. Khóa phụ thuộc cấu hình; không cam kết cache từ nhận dạng chính luôn tương thích. Không bỏ bước xác minh model.
- Chấp nhận khác biệt một số dấu câu hội thoại khi nội dung còn lại khớp, giữ nguyên từng ký tự gốc khi ghép lại; nếu câu có chữ số và dấu câu khác nhau, từ chối. Không nới ngưỡng hỗ trợ người nói, ranh giới thời gian, thời lượng tối thiểu hoặc điều kiện chống chồng lấn.
- Báo cáo tổng số câu và nguyên nhân từ chối theo nhóm; đề xuất vẫn phải duyệt. Nhãn Sherpa chỉ đối chứng, không tự gán nhân vật. Đường cũ analyze/propose_splits mặc định vẫn bảo toàn tương thích (bổ sung bảo vệ karaoke).
- Sửa tên Portable còn RC200 trong hai script.

## Chưa hoàn thành
Không có ASR từng vùng, nhận dạng lại theo VAD, chuẩn hóa Unicode đa cấp, ánh xạ vai cũ, căn chỉnh toàn cục, liên kết dịch một-nhiều, trung tâm tối ưu chung. Không bỏ bảo vệ câu đã gán vai hoặc bản dịch liên kết. Sherpa vẫn phân tích nguồn đầy đủ nếu cần, ASR vẫn phân tích nguồn đầy đủ nếu có ứng viên. Không có benchmark model thật, không có nghiệm thu Windows hoặc full suite. Các tồn đọng RC201/RC200 vẫn còn.
