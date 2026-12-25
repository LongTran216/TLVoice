# RC881 – Kiểm chứng bố cục dùng chung
- Kế thừa RC880, không thay đổi thông số xuất, engine AI hay model.
- Dùng chung valid_splitter_sizes cho hai workspace; chấp nhận định dạng JSON cũ của Composer và CSV cũ của Video & Lồng tiếng. Từ chối bool, float, số âm, zero, quá giới hạn và số lượng cột sai. Giữ giới hạn riêng của hai workspace để tránh thay đổi chính sách tương thích.
- Composer khôi phục kích thước đầy đủ đã lưu khi mở lại cả hai panel bên. Khi chưa có cấu hình, dùng mặc định 260:760:300.
- VNVOICE_SAFE_START=1 bỏ qua kích thước splitter lưu lúc khởi động ở hai tab; Composer mở panel mặc định, không ghi đè trạng thái hiển thị trong lúc khởi tạo. Thao tác người dùng sau khởi tạo vẫn có thể lưu thiết lập.
- Kiểm thử hồi quy đã chọn: 170 đạt, gồm 11 trường hợp mới. Linux; không có PySide6, chưa kiểm tra giao diện Qt, DPI Windows, Preview xuất thực tế hay benchmark AI. Không phải hợp nhất toàn bộ Preview engine.
