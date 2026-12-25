# RC179 – Intelligent Workspace Completion

## Audiobook
Trong Sách & Tài liệu, chọn Timeline audiobook và mở audiobook.json đã hoàn thành từ RC178 trở lên. Danh sách chương dùng thời lượng cộng dồn trong manifest; chọn chương, tua toàn sách, phát/tạm dừng và tự chuyển chương. Không cần TTS. Chỉ chấp nhận WAV/MP3 trong cùng thư mục, chương theo thứ tự tăng và mốc liên tục. Kiểm tra sai lệch thời lượng decoder 250 ms khi nạp chương. Không sửa file gốc.

## Proxy thử nghiệm
Trong Video Editor, mở nguồn và đợi nạp metadata, bấm Proxy, chọn file MP4 mới. Sau khi tạo, chỉ gắn vào Preview nếu metadata tương thích và người dùng đồng ý. Bấm Proxy lần nữa để trở về nguồn gốc. Chuyển nguồn có thể dừng phát; giữ vị trí tua. Nhận dạng, thumbnail, lồng tiếng và xuất vẫn dùng nguồn gốc. Nếu không tương thích, chỉ xem độc lập. Không chứng nhận đồng bộ từng frame hoặc VFR. Không bật mặc định.

## Tồn đọng
Nghiệm thu Qt/Windows 11, model AI thật, proxy VFR và xoay, Portable Offline, hiệu năng nhận dạng và TTS, Worker Isolation toàn hệ thống, quản lý dung lượng cache. Giữ trạng thái thử nghiệm của các thuật toán trước. Không thêm dependency bắt buộc.
