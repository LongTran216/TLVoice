# RC217 – Unified Model Manager
- Cài đặt > Model & môi trường > Whisper: bảng Model / Trạng thái / Dung lượng; chọn dòng để chọn model tải, tooltip tên file thiếu, đường dẫn và mục đích.
- Phân biệt chưa cài, thiếu file, đủ file (chưa suy luận), quét chưa đủ. Tổng dung lượng logic, không phải dung lượng vật lý. Không tự tải, không tự xóa model.
- Kiểm tra thư mục chịu lỗi OSError; không duyệt thư mục liên kết bên trong cây model. Không xác minh checksum hoặc suy luận.
- Giữ nguyên chính sách RAM, chức năng RC216 và công cụ cài ngoài tiến trình. Chưa hợp nhất kiểm kê toàn bộ engine; chưa tự phục hồi RAM, chưa kiểm thử GUI Windows, model thật hoặc toàn suite.
- Lượt đầu 31 đạt, 1 lỗi phân loại thư mục chưa tồn tại; sửa và chạy nhóm mở rộng 117 đạt.
