# RC590 – Guided Speech Alignment (ứng viên mã nguồn)

## Phạm vi
- Dùng lại một chỉ mục word timestamp cho đối chiếu cục bộ và thích ứng.
- Tận dụng độ lệch chung / độ trôi đã được xác lập bằng các mốc khớp chính xác để tìm các câu nằm giữa những mốc đồng thuận. Không ngoại suy. Không tạo timestamp từ dự báo: luôn yêu cầu ứng viên word timestamp thật.
- Giữ cửa sổ ±2,5 giây quanh mốc dự báo, giới hạn độ lệch đầu/cuối tuyệt đối 15 giây, giữ ngưỡng gần đúng 88% và các điều kiện biên văn bản RC589.
- Cho phép giữ ứng viên mốc chính xác tạm thời trong pipeline nội bộ cho đến khi đánh giá cả nhóm. API propose_adaptive mặc định vẫn kiểm tra như cũ. Bắt buộc kiểm tra xung đột toàn nhóm, câu khóa, karaoke và giới hạn video trước khi trả đề xuất.
- Các đề xuất tìm theo mốc lệch ngoài cửa sổ cũ được đánh dấu cần nghe lại, không chọn sẵn. Không tự áp dụng nội dung hoặc thời gian.

## Đối chứng
Dữ liệu tổng hợp 4 câu, mỗi câu 1 giây, cách nhau 4 giây, timestamp lời nói lệch +5 giây; câu thứ hai có một ký tự khác. RC589: 0/4 đề xuất; RC590: 4/4 đề xuất, 3 exact, 1 near/guided, sai số timestamp so với dữ liệu tham chiếu 0 ms nếu áp dụng đủ nhóm. Không phải benchmark âm học. Kiểm thử thêm độ trôi, không ngoại suy, lặp mơ hồ, câu khóa và chỉ tạo một chỉ mục.

## Giới hạn
123 test chọn lọc đạt, 2 bỏ qua. Chưa hồi quy toàn hệ thống, chưa nghiệm thu PySide6 / Windows / DPI, chưa có model thật và video thực để đo sai số âm học. Chưa tích hợp CTC, VAD hoặc tái sử dụng timestamp giữa các tác vụ; chưa chuyển tính toán căn chỉnh ra worker. Không thay đổi model, thư viện hoặc tùy chọn mặc định. Không tuyên bố hoàn thành toàn bộ cải tổ Biên tập.
