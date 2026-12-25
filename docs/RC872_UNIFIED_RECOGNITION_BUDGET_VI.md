# RC872 – Ngân sách nhận dạng thống nhất

## Phạm vi
Kế thừa InferenceDirector, không thay thế ASR hay VAD. Nhánh phục hồi không Recall Mode trước đây dùng ngân sách cục bộ, nay chia sẻ ngân sách tùy chọn với retry và đối chứng độc lập. Chế độ không selective chỉ thống kê, không áp giới hạn mới. Giữ giới hạn cục bộ cũ. Kiểm tra khả năng đủ audio cho hai lượt trước khi nhận dạng; thời gian và số lượt thực tế vẫn được kiểm tra tại mỗi lượt. Nếu thiếu ngân sách, giữ câu gốc; không lưu stage gap thiếu hoàn chỉnh. Đổi khóa gap checkpoint để không tái sử dụng kết quả cũ khác chính sách.

## Kiểm chứng
311 kiểm thử chọn lọc đạt trên Linux/Python hiện hành. 4 kiểm thử mới với PCM và ASR/Sherpa mô phỏng. Ví dụ nguồn 10 giây, ngân sách 4 giây, retry đã dùng 2 giây, gap 2 giây cần hai lượt (4 giây): bỏ qua cả hai thay vì chạy một lượt không thể xác nhận. Một bài test cũ test_word_confidence đã thất bại trên RC871 vì thiếu cấu trúc timecode và nội dung; sửa fixture hợp lệ, bổ sung kiểm tra dữ liệu thiếu vẫn bị đánh dấu nghi vấn.

## Giới hạn
Chưa hợp nhất toàn bộ engine, chưa phân loại lỗi ngữ nghĩa, chưa Forced Alignment đa ngôn ngữ. Giới hạn chia sẻ có thể giảm recall khi ngân sách đã dùng hết. Chưa có benchmark media/model thật, chưa nghiệm thu Windows, không thay đổi Preview. Không cần model mới.
