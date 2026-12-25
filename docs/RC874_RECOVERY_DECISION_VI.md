# RC874 – Intelligent Recovery Decision Engine

Kế thừa RC873. Bổ sung `recovery_decision.py` và tích hợp vào `pipeline_recovery.py` (luồng chọn lọc chính), `coverage_asr.py` (kiểm chứng độ bao phủ), `subtitle_ai.py`, `timecode_intelligence.py` và `recognition_report.py`.

- So sánh riêng nội dung và thời gian. Với câu yếu được nhận dạng lại cùng nội dung và điểm tin cậy cải thiện, chỉ thay kết quả khi biên tương ứng đồng thuận trong dung sai 350 ms. Khi mâu thuẫn, giữ nguyên câu và ghi ứng viên kiểm chứng thời gian. Nếu dữ liệu gốc không hợp lệ, giữ câu để kiểm tra.
- Với hai lượt đối chứng ngữ cảnh hợp lệ và đồng thuận nội dung/thời gian, nhánh coverage chọn lọc có thể tái sử dụng bằng chứng thay vì nhận dạng lại câu yếu. Nhánh chuyên sâu không bỏ lượt kiểm tra riêng. Cả hai nhánh kiểm chứng timecode nội bộ khi xét phục hồi khoảng trống hoặc đề xuất thiếu từ.
- Chỉ đưa ứng viên thời gian vào danh sách căn chỉnh precise khi khớp duy nhất nội dung và timecode hiển thị ban đầu; không dò tìm gần đúng. Giữ giới hạn CTC theo phút và ngân sách xác minh hiện hành. CTC hiện chỉ hỗ trợ tiếng Trung; không tự tải model hoặc bật CTC ở chế độ fast/balanced. Báo cáo số ứng viên khớp/không khớp; cảnh báo kiểm tra sau căn chỉnh không chứng minh lỗi còn tồn tại hay đã được sửa.
- Kiểm thử tổng hợp: đối chứng ngữ cảnh đủ bằng chứng giảm 3 xuống 2 lượt trong nhánh chọn lọc; một lượt retry cùng chữ nhưng lệch biên 500 ms không tự ghi đè câu gốc. Kiểm thử xung đột timecode từng từ, trường hợp ghép trùng nội dung, báo cáo không lộ transcript. Các con số không phải benchmark tốc độ hoặc chất lượng ASR thực tế.

Giới hạn: 350 ms là ngưỡng kế thừa chưa hiệu chuẩn dữ liệu thật. Chính sách thận trọng có thể giữ lại timecode sai cần căn chỉnh; câu bị chia/ghép hoặc thay đổi không được tự ánh xạ sang ứng viên cũ. Chưa hợp nhất toàn bộ cache và mọi engine; chưa forced alignment đa ngôn ngữ. Chưa nghiệm thu Windows, Preview và model thực tế. Không phát sinh yêu cầu thư viện/model mới.
