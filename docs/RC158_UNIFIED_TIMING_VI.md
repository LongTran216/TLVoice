# RC158 – Unified Timing Authority

## Sử dụng
- Chọn chế độ lồng tiếng Thông minh như RC157. Bộ lập lịch nay chủ động tìm cách giảm tốc độ cực đại ngay cả khi mọi câu dưới trần 3×. Giữ độ dịch tối đa 350 ms mỗi câu, không đổi phụ đề, không chồng giọng, không kéo dài video. Nếu không có lịch khả thi, giữ chính sách dừng an toàn và checkpoint.
- Chạy Kiểm tra thời lượng TTS trước khi render nếu muốn xem các câu được dịch mốc. Báo cáo có `timing_authority` cho mỗi câu, phân biệt mốc đầu vào, mốc phát dự kiến và mốc đo được. Nguồn timecode đầu vào không xác định thì không suy diễn là OCR hoặc ASR.
- Trong chế độ Hybrid reconstruct, báo cáo JSON `fusion_review.timing_authority` (trong tệp fusion report, đối tượng `timing_authority` ở cấp gốc) giữ riêng mốc hiển thị và ước lượng lời nói. Chỉ liên kết nhóm có văn bản khớp chính xác, không mơ hồ, không cần rà soát. Chênh lệch trên 150 ms là tín hiệu xem xét, không phải lỗi chắc chắn. Không tự sửa timecode ASR theo OCR. Hộp duyệt hiển thị số vùng lệch và chưa đủ bằng chứng.

## Thuật toán
Tìm lịch với giới hạn tốc độ từ 1,3× tới 3×, mỗi bước kiểm tra tính khả thi tuyến tính theo số câu; tối đa 12 bước chia đôi. Giữ lịch gốc nếu không cần cải thiện hoặc không tìm được lịch trong giới hạn. Chừa biên nhỏ cho FFmpeg khi khả thi. Tốc độ đo được có thể khác dự tính; kiểm tra sau FFmpeg vẫn có quyền chặn xuất. Cân bằng có thể dịch mốc audio so với phụ đề; không dùng chế độ này nếu yêu cầu giữ tuyệt đối mốc phát. Chế độ safe/custom/strict/off không đổi chính sách.

## Giới hạn
Chưa hợp nhất tất cả module căn chỉnh, chưa liên kết tự động ba lớp bằng ID xuyên dự án, chưa thêm dịch theo thời lượng hoặc forced alignment mới. Báo cáo Hybrid áp dụng đường reconstruct chính, chưa bao phủ các phương thức fuse khác. Kiểm thử trên Linux, chưa nghiệm thu GUI Windows và model thật. Mức tăng tốc chưa được benchmark. Không thêm dependency.
