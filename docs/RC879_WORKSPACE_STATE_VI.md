# RC879 – Persistent Composer Workspace & Preview Integrity

- Lưu trạng thái Nguồn, Cấu hình, Xuất MP4, Nâng cao và Xem khung xuất vào QSettings riêng của composer; không thay đổi cấu hình xuất.
- Khôi phục bố cục mặc định bằng một nút: hiện ba panel, đóng Nâng cao, bật Xem khung xuất, đặt lại tỷ lệ splitter 260:760:300. Không lưu kích thước splitter tùy chỉnh.
- Khi revision thay đổi, ngừng mẫu xuất đang phát; không ảnh hưởng việc xem video nguồn hoặc audio chương. Khi dừng, xóa đường dẫn preview đang hoạt động; mở ngoài sử dụng đường dẫn chụp trước khi dừng. Tệp preview không tồn tại cũng xóa trạng thái cũ.
- Kiểm thử chọn lọc 131 đạt, gồm 5 mới; kiểm tra callback bằng AST/mock và kiểm thử các engine trước. Không có PySide6 hoặc Windows trong môi trường này, chưa nghiệm thu trực quan, DPI, phát media thật hoặc benchmark model. Không thay đổi engine nhận dạng, không bổ sung model, không hoàn thành đồng bộ toàn bộ hai tab.
