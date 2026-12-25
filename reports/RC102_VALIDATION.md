# RC102 – Compact Workspace & Navigation

Nền RC101. Sửa ba ảnh phản hồi: nhóm âm thanh top-align và không ép chiều cao bằng nhau; giọng/tốc độ bố trí theo form; nguồn video dạng nút dài; tab Biên tập/Âm thanh/Xuất file chuyển trang thật với editor container giữ nguyên bảng, preview, timeline, inspector. Đưa tab lên dưới nguồn video. Kiểu chữ, màu, viền và hiệu ứng lên đầu Inspector; vị trí thu gọn mặc định, X/Y cùng hàng; thiết lập ghi cứng cuối. Không đổi engine hoặc dependency.

Kiểm thử tập trung RC91–RC102: 105 đạt, 1 bỏ qua (PySide6 chưa có). Bao gồm kiểm thử callback chuyển trang với đối tượng giả, kiểm tra cấu trúc layout. Cập nhật sáu assertion bố cục cũ, trong đó hai assertion đã không còn đúng từ RC101; sửa script VERIFY_GUI để kiểm tra cấu trúc hiện hành. Compileall src và scripts đạt. Chưa chạy đầy đủ bộ hồi quy, chưa chạy GUI Qt/Windows, DPI hoặc inference. Cần nghiệm thu kéo thả, khoảng cách và chuyển tab trên máy thực. Không tuyên bố đã đo kích thước thực tế.
