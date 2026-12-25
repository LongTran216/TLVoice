# RC168 – Adaptive Memory & Production Performance

Nền tảng RC167. Không thêm dependency, không thay đổi cấu hình giọng, thuật toán chia đoạn hay khóa checkpoint.

## Sử dụng
Trong Sách & Tài liệu bật Tách tiến trình audiobook và Tự tiếp tục một lần khi RAM phục hồi. Áp dụng cho xuất audiobook thông thường, không áp dụng cho bản sửa JSON hoặc yêu cầu tạo lại đoạn. Tùy chọn giữ mặc định cũ (tắt tự tiếp tục).

Sau mỗi đoạn TTS mới được kiểm tra và lưu WAV, worker lấy mẫu RSS của chính nó và RAM khả dụng. Bốn mẫu đầu là warm-up; mẫu thứ tư làm mốc, sau đó cập nhật mốc nếu RSS thấp hơn. Nếu RAM còn dưới 3 GiB và RSS vượt mốc ít nhất 512 MiB đồng thời ít nhất 20% trong ba mẫu liên tiếp, worker tạm dừng hợp tác. Không coi đây là bằng chứng rò rỉ RAM. Mẫu thiếu thông tin đặt lại chuỗi cảnh báo. Không kiểm tra trên cache replay. Khi worker kết thúc, tiến trình cha chờ tối đa 30 giây; nếu RAM khả dụng ít nhất 3 GiB trong hai lần đo liên tiếp và nguồn không thay đổi, chạy lại đúng một lần. Nếu vẫn gặp áp lực, dừng an toàn. RC161 vẫn kiểm tra RAM tại ranh giới suy luận.

## Đo hiệu năng
`progress.json` trong checkpoint có `performance`: new_chunks, reused_chunks (bao gồm copied_chunks), copied_chunks, synthesis_seconds, review_seconds (kiểm tra narration), merge_seconds. Đây là số đo của lượt chạy chương hiện tại, không phải tổng lịch sử; chương đã xác minh có thể bỏ qua pipeline. Số giây TTS bao gồm các lần thử lại, nhưng không bao gồm toàn bộ thời gian chuẩn bị/kiểm tra tín hiệu. Báo cáo `book-worker-*.json` trong LOG_DIR có RSS đỉnh lấy mẫu, RAM khả dụng thấp nhất lấy mẫu, trạng thái kết quả, memory_pause và growth_guard.

Đối với bản sửa, chỉ kiểm tra tín hiệu một lần đối với WAV cache đích hợp lệ; nếu cần sao chép, vẫn xác minh cả bản nguồn và bản sao trước khi xuất bản. Không hardlink để tránh liên kết file có thể bị chỉnh sửa ngoài ứng dụng.

## Tồn đọng
Chưa đo TTS/Whisper thật hoặc RAM Windows, chưa kiểm chứng GUI/Portable; guard không ngắt native inference đang chạy, không đảm bảo phát hiện mọi tăng trưởng bộ nhớ. Chưa thêm cache theo nội dung xuyên tài liệu, chia đoạn động, benchmark audiobook toàn diện, timeline audiobook, Proxy Video mới hay quản lý worker xuyên mọi tác vụ. Tự resume vẫn không áp dụng bản sửa/ép tạo lại. Các mẫu RSS chỉ là số đo tiến trình, không phải toàn bộ cây tiến trình. Không thay đổi thuật toán để đánh đổi chất lượng lấy tốc độ.
