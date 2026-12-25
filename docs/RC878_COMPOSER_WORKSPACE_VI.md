# RC878 – Ghép video & âm thanh

## Giao diện
- Thanh Hiển thị: Nguồn, Cấu hình, Xuất MP4. Mặc định hiện đủ; ẩn/hiện độc lập trong phiên.
- Splitter ưu tiên Preview (260:760:300 là tỷ lệ khởi tạo, không phải kích thước cố định). Nguồn và cấu hình có thanh cuộn dọc.
- Nút đổi thứ tự 32 px logic; thanh phát và thời gian chung hàng; Bố cục không kéo giãn cả hàng.
- Nén SSIM, FPS thích ứng và dung lượng mục tiêu chuyển vào Tùy chỉnh nâng cao. Giữ nguyên giá trị, callback và ComposeOptions.
- Đổi chế độ Preview xóa đường dẫn nguồn cũ để tránh mở nhầm tệp ngoài.

## Phục hồi
Bộ CompletionPipeline ghi lý do dừng kiểm chứng nội dung: dữ liệu thay đổi, số liệu không hợp lệ, không còn câu đủ điều kiện, không tiến bộ hoặc đạt giới hạn nhóm. Không tăng giới hạn ba nhóm, không tự đổi chiến lược CTC. Trạng thái lý do chỉ trong phiên, chưa lưu xuyên phiên.

## Nghiệm thu
147 kiểm thử chọn lọc đạt; gồm 9 trường hợp mới. Kiểm tra cú pháp ba module. Bài kiểm thử bố cục RC771 cập nhật tỷ lệ splitter theo thiết kế mới; các kiểm thử giao diện mới kiểm tra mã và callback mô phỏng, không phải render Qt. Môi trường thiếu PySide6, chưa nghiệm thu Windows/DPI/Preview thật, chưa benchmark ASR thực tế. Không thêm model hoặc dependency.
