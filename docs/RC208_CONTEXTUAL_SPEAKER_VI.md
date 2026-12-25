# RC208 – Contextual Speaker & Acoustic Intelligence
- Chuyển nút tạo lại giọng từ hàng toàn chiều rộng trong Âm thanh vào nhóm thao tác câu trong Inspector Nội dung; thêm lệnh chuột phải trên block phụ đề Timeline. Giữ nguyên hàm xử lý, điều kiện chọn đúng một câu và hàng đợi.
- Dùng cùng giới hạn ngữ cảnh 250 ms và trung điểm khoảng trống cho sàng lọc ứng viên, nhận dạng vùng và đối chiếu từ. Nếu ngoài timecode cũ có bằng chứng người nói khác trong vùng an toàn, không loại ứng viên quá sớm. Đây chỉ là điều kiện kiểm chứng, không tự động tách hoặc gán vai; ngưỡng từng từ, khớp văn bản, bảo vệ karaoke/khóa/nhân vật và kiểm tra chồng lấn giữ nguyên.
- Không bổ sung thư viện hay kích hoạt lại cảm xúc lời thoại.
- Hạn chế: có thể tăng lượt ASR khi ngữ cảnh có người khác; chưa xử lý đồng thời biên chung của hai câu sát nhau, chưa ánh xạ danh tính, chưa benchmark model thật hay kiểm tra GUI Windows. Chưa hoàn thành toàn bộ phạm vi RC208 hoặc các tồn đọng RC206–207.
