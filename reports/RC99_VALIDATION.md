# RC99 – Smart Editing Workspace
Nguồn: VNVoice_18_RC98_Refined_Video_Workspace_Source(3).zip.

## Thay đổi đã triển khai
- Danh sách câu dùng cùng bảng Qt, chuyển sang trái Preview khi cửa sổ rộng >=1320px, trở lại dưới Preview khi <1240px. Giữ trạng thái đóng/mở đã lưu. Không nhân bản dữ liệu.
- Thanh trên hiển thị tên video, menu AI theo thứ tự nhận dạng/phân vai/dịch/lồng tiếng/kiểm tra; dùng callback và cấu hình cũ. Nút xuất xanh ngọc, thêm nút tái tạo câu trong Inspector.
- Chọn câu không kích hoạt lại toàn bộ pipeline cập nhật Timeline; giữ cập nhật lựa chọn trực tiếp. Khóa timeline chặn thêm/xóa qua menu.
- Xử lý tự động bắt lỗi bảng phụ đề, kiểm tra đường dẫn hàng đợi trùng, dọn snapshot nếu tạo hàng đợi thất bại.
- Chỉ dành tên đầu ra render sau khi kiểm tra cấu hình và chữ ký nguồn thành công.
- Không thêm dependency; không thay engine AI, cài đặt hoặc định dạng dữ liệu.

## Kiểm thử
- Nhóm RC97/98/99: 35 passed, gồm 11 trường hợp mới. AST/compileall nguồn Python đạt.
- Kiểm thử tĩnh không thay thế nghiệm thu GUI Windows. Môi trường Linux không có PySide6, không có mô hình AI thực tế; không có benchmark tốc độ mới.

## Tồn đọng
Media bin dạng thumbnail, docking Inspector toàn diện, workflow tự dịch Gemini trong Production, mô hình dữ liệu độc lập và editor song ngữ, benchmark ASR/TTS/Sherpa, DPI/playback Windows, Portable Offline. Chưa hoàn tất nâng cấp toàn diện mọi tác vụ. Các yêu cầu cũ tiếp tục được giữ trong báo cáo RC98.

## Nghiệm thu Windows
Giải nén thư mục mới; INSTALL.bat nếu chưa có môi trường; VERIFY.bat, VERIFY_GUI.bat, VERIFY_DPI.bat; START_VNVOICE.vbs. Mở Danh sách, thử resize qua 1320/1240/1080 px, chọn câu, khóa timeline rồi thử thêm/xóa, tạo lại một câu, thử hủy xuất và thử hàng đợi trùng tên. Dùng video thật để kiểm tra timecode, độ dài audio và chất lượng phân vai.
