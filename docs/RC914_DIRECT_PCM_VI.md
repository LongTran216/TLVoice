# RC914 – Intelligent Export Engine

- Chỉ tái sử dụng WAV RIFF PCM signed 16-bit, 48 kHz, đúng số kênh, có dữ liệu hoàn chỉnh và thời lượng khớp probe; RF64, định dạng khác, cấu trúc không chắc chắn và chương bị cắt khi tạo mẫu vẫn dùng bộ chuẩn hóa cũ. Khi bật cân bằng LUFS, không dùng fast path.
- FFconcat sử dụng đường dẫn local file đã escape; chỉ cho phép protocol file. Không sao chép, sửa hoặc tạo hardlink đến tệp nguồn. Kiểm tra snapshot trước và sau xử lý như trước.
- Báo cáo direct_chapters và direct_pcm_bytes (payload PCM trung gian tránh ghi, không phải dung lượng tổng tiết kiệm). Dự toán ổ đĩa lúc xuất đầy đủ trừ payload đủ điều kiện; dự toán UI và preview vẫn bảo thủ.
- Hai chương mono 48 kHz dài 1 giây: tránh 192000 byte payload PCM tạm; thử nghiệm đối chứng PCM giải mã từ MP4 trùng từng byte. Ba chương gồm hai WAV hợp lệ và một WAV 44,1 kHz: chỉ 1 lượt chuyển PCM thay vì 3. Mẫu 1,25 giây giữ cắt chính xác. Kiểm chứng tên tệp tiếng Việt có dấu nháy trên Linux.
- 25 kiểm thử mục tiêu và media (5 mới), 249 kiểm thử hồi quy khác, tổng 274 ca đạt. Không có benchmark thời gian trên dữ liệu người dùng, không nghiệm thu Windows/Qt, không thay đổi engine AI hay giao diện.
