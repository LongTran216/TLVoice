# RC167 – Intelligent Audiobook Editing Workspace

## Sử dụng
1. Mở tài liệu, chọn giọng, định dạng, kích thước đoạn và các tùy chọn đọc như lần xuất trước.
2. Chọn **Xem các đoạn của chương**, chọn số thứ tự chương.
3. Chọn một đoạn. **Nghe audio đã tạo** phát WAV checkpoint đúng nguồn, giọng, cấu hình và nội dung. Đây là WAV trước bước ghép/tốc độ xuất, không phải audio chương cuối cùng.
4. Sửa văn bản trực tiếp; giữ nguyên ID đoạn, không được để trống hoặc vượt giới hạn ký tự. **Lưu bản sửa** ghi JSON riêng và điền phạm vi chương. Không sửa tài liệu gốc.
5. Chọn **Xuất tài liệu gốc theo chương** (khi ô bản sửa có giá trị, xuất bản sửa riêng). Tệp JSON được kiểm tra hash toàn chương và hash từng đoạn gốc; bản xuất sửa có thư mục riêng. Audio của các đoạn không đổi được sao chép từ checkpoint nguyên bản hợp lệ, đoạn thay đổi được tổng hợp mới. Có thể xuất lại cùng bản sửa để tiếp tục. Xóa ô bản sửa để quay về bản gốc; nút Mở bản sửa dùng lại JSON đã lưu.

## Thiết kế
- Không thêm dependency; giữ các chính sách chất lượng RC166 và worker RC162.
- Bản sửa chỉ gồm một chương; nếu muốn sửa nhiều chương, lưu từng bản sửa riêng. Mỗi lần xuất có thể chọn phạm vi chứa chương đã sửa. Không tự đồng bộ các bản xuất khác.
- Cache bản sửa tách biệt với bản gốc. Nếu tạo một bản sửa khác, chỉ dùng lại cache nguyên bản cho đoạn không đổi; chưa tái sử dụng mọi đoạn giữa các biến thể sửa khác nhau. Tốn thêm dung lượng do sao chép WAV.
- Từ chối JSON không hợp lệ, sai tài liệu, sai hash, ngoài phạm vi, đoạn trống hoặc quá dài.
- Không tự khởi động lại worker đối với bản sửa ngoài (JSON có thể bị đổi trong lúc chờ RAM); chạy lại thủ công để tiếp tục.
- Phát WAV hiện có, không tự tổng hợp giọng mẫu. Không chỉnh sửa âm thanh, không thay đổi ID đoạn hoặc tài liệu nguồn.

## Tồn đọng
GUI Windows, TTS/ASR thật, toàn bộ suite, Portable Offline chưa nghiệm thu. Theo dõi tăng RSS theo thời gian, tái khởi tạo chủ động, timeline audiobook, sửa nhiều chương, tự cập nhật các bản xuất khác, proxy video và cache bằng chứng hợp nhất chưa hoàn thành. Không có benchmark tốc độ/RAM mới.
