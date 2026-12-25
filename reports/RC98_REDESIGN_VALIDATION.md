# RC98 Redesigned Workspace – báo cáo phát hành
Phiên bản nội bộ 18.0.6rc98, không đổi số RC. Mã nguồn dựa trên RC98 cũ, không bổ sung dependency bắt buộc.

## Phạm vi thực tế
- Bỏ bốn nút chuyển nhanh Nhận dạng/Dịch, Kiểu chữ, Âm thanh/TTS, Thiết lập xuất. Các thiết lập gốc vẫn tồn tại; nguồn phương tiện có thể thu gọn, không phải panel quản lý dự án mới độc lập. Lệnh biên tập/chất lượng/xuất phụ đề được đưa vào thanh Timeline. Menu chuột phải hỗ trợ sửa, nghe, nhận dạng lại, duyệt vai, tạo lại TTS, xóa.
- Inspector hiển thị thông tin theo track/vùng/câu; chưa có đủ điều khiển riêng về hiệu ứng, cảm xúc và TTS theo mọi đối tượng. Khi không chọn câu, ẩn các trường sửa câu. Nguyên ngữ liên kết chỉ đọc, chưa có trình chỉnh sửa song ngữ độc lập.
- Track lời nói độc lập từ bản đồ Speech-First VAD/Sherpa, kiểm tra chữ ký nguồn và độ dài, lưu xuyên phiên. Có nghe vùng và nhận dạng bổ sung khoảng nghi thiếu 0,2–25 giây (Whisper, ngôn ngữ xác định, trước khi dịch). Mốc vùng VAD là tạm thời, cần duyệt/căn chỉnh. Không tự tạo vùng từ phụ đề.
- Tạo lại TTS theo câu chọn và UUID, ép tổng hợp lại câu chọn, tận dụng cache hợp lệ của các câu khác và ghép lại track. Các câu cache miss có thể phải tổng hợp lại. Chưa nghiệm thu inference VieNeu hoặc ghép thực tế Windows.
- Xử lý tự động sử dụng Production/Batch có checkpoint, hỗ trợ cấu hình Speech-First và model Whisper; chưa tích hợp Gemini vào chuỗi tự động, chưa đồng nhất API. Không thay thế các thiết lập tác vụ độc lập.
- Giữ chỉ mục Preview/Timeline, cache và bảo vệ dữ liệu RC94–98. Chưa có benchmark tài nguyên thực tế, chưa chuyển hoàn toàn dữ liệu/khóa vai/checkpoint AI sang UUID, chưa nghiệm thu Portable Offline.

## Kiểm thử
Toàn bộ pytest trên mã nguồn cuối: 1548 passed, 6 skipped, 0 failed, 68.64s (Python 3.13.5 Linux). Hai kiểm tra tĩnh về bố cục cũ RC20/RC91 được cập nhật theo bố cục mới; các kiểm tra giữ instance Timeline, lưu trạng thái và tín hiệu vẫn được giữ. Kiểm tra cú pháp Python 3.11 bằng AST: 450 tệp src/tests/scripts. Không có PySide6 trong môi trường nên chưa chạy MainWindow thật; cần chạy VERIFY_GUI.bat trên Windows 11. Không công bố cải thiện CER/DER/RTF hoặc đã nghiệm thu GPU/CPU inference, portable. Chi tiết pytest: test_results/RC98_REDESIGN_FULL_PYTEST.txt.

Đây là bản ZIP thiết kế lại có thể đưa vào kiểm thử Windows, không phải xác nhận hoàn thành toàn bộ 12 hạng mục.
