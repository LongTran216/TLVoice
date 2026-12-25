# RC207 – Unified Speaker & Voice Director

## Thay đổi thực tế
- Một bảng gán giọng duy nhất trong Nhận dạng & Dịch → Phân vai & gán giọng. Không còn cửa sổ quản lý giọng độc lập trong Âm thanh. Hộp duyệt từng câu vẫn dùng để nghe và xác nhận.
- Giữ các callback quản lý vai, hồ sơ, thư viện, nghe nguồn, nghe mẫu, gán tự động và khóa. Gộp hai phạm vi thử lại thành menu Kiểm tra lại; chỉ hiển thị trong chế độ Nam/Nữ như trước. Công cụ nâng cao thu gọn mặc định.
- Bỏ giao diện, hàm duyệt cảm xúc, truyền tùy chọn cảm xúc và bám nhịp trong lồng tiếng. Tùy chọn cũ được bỏ qua tại cấu hình hiệu dụng sản xuất và hai phía IPC worker. Không sửa file hàng đợi gốc hoặc xóa báo cáo/mẫu giọng người dùng.
- Giữ module lịch sử/API mức thấp và kiểm thử tương thích; SenseVoice và các module dùng chung với ASR vẫn còn. Không tuyên bố đã xóa toàn bộ mã thư viện cảm xúc. Thuật toán phân vai, TTS, căn timecode giữ nguyên RC206.
- Hướng dẫn sử dụng cập nhật; Portable đồng bộ tên RC207.

## Cách sử dụng
1. Mở Nhận dạng & Dịch → Phân vai & gán giọng. Chọn chế độ, số người nói và bấm Phân vai.
2. Chọn giọng tại bảng. Dùng Tự gán giọng hoặc Duyệt & khóa vai; chọn vai để nghe mẫu/nguồn.
3. Mở Công cụ nâng cao khi cần đổi tên, gộp vai, lưu/đối chứng hồ sơ, khóa câu hoặc làm mới thư viện.
4. Sang Video & Lồng tiếng → Âm thanh, bật Sử dụng giọng phân vai và tạo lồng tiếng. Tạo lại giọng câu vẫn ở tab Âm thanh.

## Kiểm thử và giới hạn
- Hồi quy chọn lọc 222 đạt, 1 bỏ qua, 0 lỗi, 15,66 giây (Linux, thiếu Qt). Không phải toàn suite. Launcher worker Python thực với WAV checkpoint và đường dẫn cảm xúc cũ không tồn tại đã đạt.
- Kiểm thử bố cục chủ yếu phân tích mã nguồn. Chưa kiểm tra GUI Windows, model thật, EXE Portable. Không có benchmark chất lượng phân vai hoặc RAM.
- Tồn đọng RC206: tái cấu trúc chuỗi câu liền kề, ánh xạ nhân vật theo ngữ cảnh, CTC chọn lọc, phục hồi lời thoại thiếu, trung tâm tối ưu phụ đề và điều phối RAM. Bản này ưu tiên yêu cầu mới về giao diện và ngừng cảm xúc.
