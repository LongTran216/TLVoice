# RC880 – Persistent Splitter & Preview Result Integrity

Kế thừa RC879. Lưu kích thước ba cột composer vào QSettings (JSON ba số nguyên dương); chỉ ghi khi hai panel bên đang mở, không ghi kích thước 0 do ẩn panel. Khôi phục bố cục xóa khóa splitter, không thay đổi thông số mã hóa. Giá trị sai định dạng quay về [260,760,300]. Qt tự điều chỉnh theo không gian khả dụng.

Callback xuất mẫu kiểm tra revision trước khi ghi last_preview và _sample_revision. Mẫu hoàn thành muộn của cấu hình cũ không ghi đè kết quả hiện hành. Không xóa file mẫu, không thay đổi luồng xuất MP4 chính.

Kiểm thử: 112 passed, 19.28s; 13 trường hợp mới. Cập nhật fixture mock RC879 để hỗ trợ xóa khóa QSettings và assertion tĩnh RC767 theo cấu trúc callback mới. Kiểm thử Linux; chưa nghiệm thu Qt/Windows/DPI, chưa đồng nhất hai tab, chưa benchmark ASR hoặc hoàn thành Unified Production Release. Không bổ sung model/thư viện.
