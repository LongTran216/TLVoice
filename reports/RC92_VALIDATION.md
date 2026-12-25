# RC92 — Startup Stability & Native Workspace

## Nguồn kiểm tra
- ZIP RC91 thực tế: VNVoice_18_Corrected_Workspace_RC91_Source.zip
- SHA-256 RC91: `ac52ba57e280f394cf65504034f8c948bbf9c967948091f6e45e72904f3cc68d`.
- Đối chiếu mã RC91 với RC89: RC91 có thay đổi CompactFlow, toggle Timeline, bố cục Phụ đề, tài liệu và metadata; không phải ZIP chỉ đổi tên.

## Phát hiện và xử lý
1. Layout CompactFlow tự triển khai các virtual method QLayout trong quá trình dựng MainWindow. Chưa có traceback hoặc Qt runtime để chứng minh đây là nguyên nhân lỗi trên máy người dùng. RC92 loại bỏ lớp này khỏi mã chạy và dùng QFormLayout/QHBoxLayout gốc Qt; giữ CompactLayout thuần Python làm kiểm thử lịch sử, không dùng trong GUI.
2. Panel `opts` trước đây có thể được hiển thị khi chưa gắn vào trang (khi QSettings lưu mở panel). RC92 parent trực tiếp bằng `QGroupBox(w)`, thêm vào layout trước khi gọi toggle; không ghi trạng thái lúc khởi tạo. Đây là lỗi trình tự có thật, nhưng tác động tới lần lỗi cụ thể chưa được xác minh.
3. Timer tự lưu, đồng bộ thư viện và làm mới tác vụ chỉ chạy sau khi dựng xong MainWindow. Bỏ hai lượt làm mới bảng speaker đã được `refresh_voices` thực hiện.
4. Safe Start đóng các panel, bỏ qua hình nền/độ trong suốt/theme tùy chỉnh và khôi phục geometry; giữ dữ liệu gốc. Không tự ghi đè trạng thái các panel khi khởi tạo. Đọc giá trị panel/số người nói có fallback.
5. Ghi log phiên bản và package thực tế; log từng trang và thời lượng khởi tạo. Không vô hiệu hóa quitOnLastWindowClosed và không giữ tiến trình chạy ngầm.
6. Giữ nút thu gọn Timeline, cùng một đối tượng ProTimeline, bỏ lịch cập nhật dữ liệu khi ẩn, làm mới khi mở. Giữ font popup giới hạn và toàn bộ điều khiển phụ đề.
7. Sửa preflight model phân vai lại Nam/Nữ: dùng chung kiểm tra voice classifier, engine và Sherpa trước khi enqueue; kiểm thử giả lập thiếu model cho ba đường xử lý.

## Kiểm thử toàn bộ và đối chứng RC91
Lệnh: `VNVOICE_DATA_DIR=<temporary directory> PYTHONPATH=src python -m pytest -q --disable-warnings`.
- Lần kiểm thử candidate đầu: 1475 passed, 3 failed, 6 skipped (48.42s).
- Cả 3 lỗi được chạy lại trên ZIP RC91 nguyên bản và đều tái hiện: `test_model_preflight_before_enqueue` (lỗi thật của retry), `test_translation_and_speaker_visibility` (tiêu chí cũ RC32, RC72 cần giữ số người nói trong gender mode), `test_valid` (tiêu chí cũ cho dịch Batch offline đã bỏ từ RC67).
- Đã sửa logic preflight, cập nhật hai tiêu chí cũ theo chính sách đã thống nhất và thêm kiểm thử từ chối dịch Batch khác ngôn ngữ. Các kiểm thử điều hướng tĩnh được cập nhật theo việc thêm logging page builder, không loại bỏ yêu cầu điều hướng.
- Lần cuối: **1484 passed, 6 skipped, 0 failed in 47.38s**. Log đầy đủ: `reports/test_results/RC92_FULL_PYTEST.txt`.
- Kiểm tra AST với grammar Python 3.11: 440 file hợp lệ. Môi trường chạy pytest là Python 3.13.5/Linux; chưa thử runtime Windows/Python 3.11.
- Bổ sung smoke test chạy entrypoint `main` thực tế, điều hướng 9 phân hệ, kiểm tra panel đã lưu mở, toggle Timeline và Karaoke, hình học cặp Font/Cỡ chữ và vòng lặp sự kiện. Chạy hai tiến trình độc lập normal/safe, dùng thư mục/thiết lập tạm, backend keyring null; không truy cập API hoặc chạy inference. VERIFY.bat chạy test offscreen bắt buộc; VERIFY_GUI.bat chạy kiểm tra native riêng.

## Chưa nghiệm thu
- PySide6 không có trong môi trường thực thi, cài thử không thành công; test MainWindow bị skip. Chưa xác nhận RC92 khởi động thành công trên Windows 11, chưa xác định chính xác nguyên nhân lỗi RC91 trên máy người dùng. Không suy diễn 1484 bài đạt là giao diện Windows đã đạt.
- Chưa chạy model inference thật, benchmark RAM, kiểm thử DPI vật lý hoặc build Portable Offline.
- Không thay đổi thuật toán dịch Gemini; Full Context, Adaptive Batch và Web Bridge cùng các mục tồn đọng RC89/RC91 vẫn cần triển khai riêng.

## Hướng dẫn khi gặp lỗi
Chạy `RUN.bat`, sau đó `RUN.bat --safe-start`. Đọc `startup.log` bằng UTF8 và gửi các dòng mới từ `Starting PID` / `Version=18.0.6rc92` đến lỗi cuối. Nếu có native log khác 0 byte, gửi file đó. Không xóa settings, DB, model hay thư viện giọng để xử lý bước đầu.
