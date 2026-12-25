# RC98 – Refined Video Workspace
Phiên bản nội bộ giữ nguyên 18.0.6rc98. Nền: VNVoice_18_RC98_Redesigned_Workspace_Source.zip.

## Thay đổi
- Bỏ tiêu đề lớn lặp lại và nhãn duyệt câu trùng. Thanh trên chỉ có Nguồn, Thiết lập, Xử lý tự động, Xuất video; nút xuất có gradient tĩnh, các nút còn lại giữ kiểu trung tính.
- Dải tab Âm thanh / Phụ đề / Xuất file được ẩn; menu Thiết lập mở đúng nhóm cũ, cuộn tới đầu nhóm khi người dùng chủ động mở. Có nút Đóng. Giữ bộ điều khiển chỉ số tab để không phá vỡ các lệnh hiện có. Giữ tùy chọn thu gọn và Safe Start.
- Preview dùng một stylesheet duy nhất, trạng thái video cùng hàng điều khiển. Không thêm animation hay thư viện. Giữ player, fullscreen, overlay, nút tải lại, âm lượng và CC.
- Inspector dùng khung viền nhẹ, chiều rộng tối đa ngang 360px, bỏ tiêu đề và timecode lặp lại; giữ các trường nội dung và thời gian, nguyên ngữ liên kết, thuộc tính track và vùng lời nói. Bố cục dọc khi cửa sổ hẹp giữ cơ chế cũ.
- Gộp hai thanh công cụ Timeline thành một. Menu Biên tập chứa thêm/xóa/tìm/sửa, các nhóm kiểm tra và xuất phụ đề; giữ undo/redo, zoom, vừa khung. Bám mốc và khóa chuyển vào menu Lớp / tùy chọn. Thanh cuộn ngang cùng dòng thông tin chọn, giữ menu chuột phải và lớp VAD/Sherpa. Không tái tạo bảng phụ đề hoặc Timeline.

## Kiểm thử
- Toàn bộ pytest: 1551 passed, 6 skipped, 0 failed, 66.80s trên Python 3.13.5 Linux.
- Chọn lọc: 44 passed, 1 skipped, 1.78s.
- AST Python 3.11: 451 file trong src/tests/scripts.
- Hai bài kiểm tra tĩnh bố cục cũ (RC20, RC92) được cập nhật để xác minh bố cục và thứ tự gắn widget mới. Ba bài kiểm tra tĩnh mới. VERIFY_GUI kiểm tra thêm việc ẩn dải tab và menu Thiết lập có thể truy cập.
- Không có PySide6 nên chưa chạy kiểm thử MainWindow, DPI, video playback hoặc kiểm tra trực quan trên Windows. Không có benchmark tốc độ mới.

## Tồn đọng
Giữ phạm vi và giới hạn ghi tại RC98_REDESIGN_VALIDATION.md: trình chỉnh sửa song ngữ độc lập, chuỗi tự động Gemini, đồng nhất API, nghiệm thu inference, dữ liệu/khóa vai/checkpoint UUID đầy đủ, Portable Offline. Đây là bản tinh giản giao diện, không tuyên bố hoàn tất toàn bộ các mục AI.
