# RC44 — Unified Audio Workspace & Gradient Finishes

## Cập nhật
Giải nén bản mã nguồn vào thư mục VNVoice, giữ `.venv`, `models`, `tools` và dữ liệu dự án. Không cần cài dependency Python mới hoặc tải lại model ACE-Step.cpp. Chạy `VERIFY.bat`, `VERIFY_WORKSPACE.bat`, `VERIFY_DPI.bat` và `VERIFY_MUSIC.bat`.

## Studio Âm thanh
Bỏ QTabWidget của Studio Âm thanh. Một trang cuộn chung chứa bốn nhóm thu gọn: Tạo nhạc AI (mở mặc định), Biên tập & xuất âm thanh, Phối âm & mastering, Thư viện âm nhạc. Không tạo lại widget khi thu gọn; giữ nội dung nhập và trạng thái. Đường dẫn engine, seed và bước suy luận nằm trong nhóm cấu hình nâng cao. Giữ kiểm tra RAM và chế độ RAM thấp RC43. Thư viện có tìm kiếm theo tên, chuyển file sang biên tập và tự mở nhóm tương ứng; đưa nhạc nền vào video vẫn hoạt động theo luồng cũ. Không thay đổi dữ liệu lịch sử.

## Hiệu ứng
Cài đặt → Hiệu ứng nút: thêm Gradient (chéo), Silk (satin), Aurora (ánh sắc), bên cạnh 5 hiệu ứng trước đây. Dùng QSS tĩnh, màu dẫn xuất từ theme, kiểm tra tương phản chữ ở các điểm gradient. Header Studio có gradient nhẹ theo cường độ; Matte hoặc cường độ 0 giữ màu phẳng. Không có blur thật, đổ bóng động hay animation nặng. Giữ 11 theme, màu cá nhân, bán kính và cường độ cũ. Không tự thay hiệu ứng đang lưu.

## Nghiệm thu
Smoke test Qt bổ sung kiểm tra mở/đóng từng nhóm và đường dẫn mở biên tập. Cần chạy trên Windows với DPI thực tế; môi trường phát triển không có PySide6. Kiểm thử Python không thay thế nghiệm thu giao diện. Không chạy lại model âm nhạc thật. RC44 ưu tiên yêu cầu thiết kế mới; Vocal/Stem Separation, timeline đa track, remix, song extension và portable offline vẫn chưa triển khai/ nghiệm thu. Không đổi backend ACE-Step.cpp hay ngưỡng RAM RC43.
