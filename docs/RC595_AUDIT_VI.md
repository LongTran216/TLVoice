# RC595 – Role-aware Content Verification (ứng viên mã nguồn)
- Cho phép kiểm chứng câu nguyên ngữ đã gán vai nhưng chưa khóa; bảo vệ karaoke kể cả thẻ ASS, giữ timecode, ID câu và trường vai. Không thay đổi thuật toán suy luận RC593.
- Kiểm tra kết quả trùng/ngoài phạm vi, nguồn và trạng thái bảng, khóa trước/sau duyệt; từ chối tạo khóa sai hoặc câu trùng mới. Cập nhật nội dung theo lô, vô hiệu cache, xác minh và khôi phục khi lỗi. Giữ cơ chế cảnh báo track lồng tiếng cũ theo fingerprint.
- 334 test chọn lọc đạt, 2 bỏ qua. Chưa nghiệm thu GUI Windows, model thật, benchmark hay hồi quy toàn bộ. Chưa hợp nhất tách câu và phân vai, CTC hoặc kiểm chứng AI văn bản. Không thêm model/thư viện.


Kiểm thử sử dụng AST trích phương thức GUI và mock, không phải Qt thật. Cần xác nhận bằng video nguyên ngữ có vai và track lồng tiếng trên Windows.
