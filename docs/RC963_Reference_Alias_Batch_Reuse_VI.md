# RC963 – Tái sử dụng giọng tham chiếu trong lồng tiếng

Trong tác vụ không có checkpoint, hai tên giọng đã đăng ký cùng trỏ đến một tệp mẫu có cùng danh tính nguồn, cùng nội dung và tốc độ có thể dùng chung WAV cơ sở. Các giọng preset khác tên, tệp riêng biệt và chế độ quality_retry không dùng cơ chế mới. Khóa checkpoint bền vững không đổi. Mẫu giọng dùng chung được kiểm tra SHA-256 ban đầu và trước khi trả kết quả hoặc công bố đầu ra. Không thay đổi thời gian bố trí từng câu.

Kiểm thử: 29 trực tiếp, 121 hồi quy mở rộng (có trùng). Hai câu cùng mẫu: một lần gọi TTS giả lập thay vì hai. Hai mẫu khác nhau: hai lần. Đầu ra cũ được giữ khi mẫu thay đổi. Chưa benchmark VieNeu-TTS thật, Windows/Qt/DPI hay toàn bộ suite. Không bổ sung model hoặc dependency.
