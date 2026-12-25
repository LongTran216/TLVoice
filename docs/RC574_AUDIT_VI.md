# RC574 — Unified Editing & Recovery Director (bản ứng viên mã nguồn)

## Rà soát menu Biên tập của RC573

- Tìm nội dung / #số câu gọi đúng `_video_find_cue` như nút Tìm… của bảng lời thoại: bỏ khỏi menu; thêm Ctrl+F trong không gian biên tập video, giữ nút Tìm… và chú thích phím tắt.
- Nhận dạng tại vị trí phát trùng với nút nhận dạng tại điểm trên thanh Timeline: bỏ lệnh trong menu chính; nút chuyên dụng bỏ ký tự ＋ để không nhầm với thêm câu thủ công. Menu chuột phải vẫn gọi nhận dạng tại tọa độ nhấp.
- Thêm/xóa câu trùng với ＋/− của bảng lời thoại: menu chỉ hiện hai lệnh dự phòng khi bảng lời thoại đang ẩn, kiểm tra khóa Timeline và lựa chọn khi mở menu.
- Quét lời thoại bị bỏ sót có mặt ở hai cấp menu. Chỉ giữ một lệnh Chỉ quét vùng nghi thiếu trong nhóm Phục hồi lời thoại. Quét (tìm bằng chứng VAD/PCM) và nhận dạng (ASR) là hai giai đoạn khác nhau, không xóa chức năng quét độc lập.
- Gom Dời timecode, Căn chỉnh theo lời thoại và Sửa chồng lấn nhỏ vào một nhóm Timecode; chúng có mục đích khác nhau (dịch thời gian thủ công, căn chỉnh dựa trên âm thanh, sửa giao nhau nhỏ).
- Kiểm tra & báo cáo, kiểm chứng âm thanh của câu đã chọn, AI kiểm chứng văn bản, tách lời thoại theo người nói: giữ trong nhóm Kiểm tra và xử lý. Không coi các phương pháp khác nhau là bản sao.
- Liên kết phụ đề gốc và Xuất phụ đề: giữ riêng. Các đường truy cập hữu ích theo ngữ cảnh của Inspector và chuột phải vẫn giữ.
- Menu chính từ 10 xuống 5 mục khi bảng lời thoại mở; 7 mục khi bảng đóng. Không đếm dấu phân cách. Dùng style riêng theo bảng màu sáng/tối/tùy chỉnh cho nút và submenu; không thêm icon tùy biến hay model mới. Hình thức thực tế và DPI phải được kiểm tra trên Windows.

## Điều phối phục hồi lời thoại

Nhận dạng vùng nghi thiếu tự kiểm tra bản đồ bằng chứng, phân biệt dữ liệu rỗng hợp lệ (tuple rỗng) với dữ liệu không hợp lệ (None). Nếu chưa có, không hợp lệ hoặc sai loại hội thoại/ca nhạc, tự gọi đường quét hiện tại. Khi quét xong, ghi bản đồ và chuyển sang hộp chọn Nhanh/Cân bằng/Chuyên sâu; chuyển tiếp bằng QTimer sau callback hoàn tất tác vụ để tránh mở hộp thoại lồng trong giai đoạn finalization. Không tự thêm phụ đề hoặc tự chọn ngân sách suy luận. Dùng quy trình kiểm duyệt kết quả hiện có. Kiểm tra lại nguồn, trạng thái phụ đề, khóa Timeline, liên kết bản dịch, loại nội dung trước khi chuyển tiếp và sau khi xác nhận chế độ. Báo lỗi của bước chuyển tiếp ngay cả khi chạy từ timer.

Nếu bản đồ hợp lệ, dùng lại các vùng đã biết; nếu không có ứng viên, không gọi ASR. Điều này không khẳng định rằng toàn bộ lời thoại đã được nhận dạng: VAD/PCM có thể bỏ sót hoặc nhận nhầm, và bản đồ quét trước đó có thể không bao phủ vùng mới được giải phóng sau khi xóa/dời phụ đề. Dùng Chỉ quét vùng nghi thiếu để chủ động tìm thêm bằng chứng. Không đổi thuật toán VAD, Whisper, model, chế độ hay ngân sách nhận dạng; chưa có benchmark suy luận thật hoặc đo tỷ lệ bỏ sót.

Menu phục hồi được vô hiệu hóa theo trạng thái mở video, khóa Timeline, hàng đợi và liên kết bản dịch. Không thực hiện truy vấn model, quét file hay suy luận chỉ vì mở menu. Các kiểm tra an toàn trong tác vụ hiện có tiếp tục hoạt động.

## Kiểm thử

- 115 kiểm thử chọn lọc đạt, bao gồm 22 trường hợp mới (tham số hóa) về menu, trạng thái, shortcut, phân loại bản đồ, tái sử dụng/quét mới, callback, hủy hộp thoại, nguồn thay đổi, thông báo lỗi và không gọi suy luận khi không có vùng.
- 3 kiểm thử lịch sử chỉ cập nhật kỳ vọng vị trí/tên lệnh; không xóa bài kiểm thử, vẫn kiểm tra đường dẫn callback cũ còn hoạt động.
- 1.173 tệp Python kiểm tra cú pháp đạt.
- Chưa có PySide6/Windows 11 và đầy đủ model AI để nghiệm thu giao diện thật, DPI, tốc độ/độ chính xác nhận dạng, RAM. RC574 là bản ứng viên mã nguồn. Không tải thêm model/thư viện.

## Checklist kiểm tra trên Windows 11

1. Giải nén ZIP vào thư mục mới; giữ nguyên model và dữ liệu hiện có theo cấu hình của bạn. Khởi chạy bằng RUN.bat.
2. Mở video nguồn, bảng lời thoại và Timeline: menu Biên tập có 5 mục, không có Tìm… hoặc Nhận dạng tại điểm trùng lặp. Nút Tìm… và Ctrl+F tìm cả văn bản và #số câu. Kiểm tra theme sáng/tối và DPI 100/125/150/200%.
3. Ẩn bảng lời thoại: hai lệnh thêm/xóa xuất hiện; khóa Timeline và kiểm tra trạng thái vô hiệu hóa; mở bảng trở lại để xác nhận tự ẩn lệnh.
4. Mở menu Timecode, Phục hồi lời thoại, Kiểm tra và xử lý. Kiểm tra mục con, menu chuột phải, Inspector, liên kết và xuất phụ đề.
5. Dự án chưa có bản đồ vùng nghi thiếu: chọn Biên tập > Phục hồi lời thoại > Nhận dạng vùng nghi thiếu…; xác nhận tự quét, hộp chọn chế độ, hủy/tiếp tục, duyệt đề xuất; không áp dụng khi nguồn hoặc phụ đề đổi. Khi bản đồ hợp lệ, xác nhận không quét lặp ngoài yêu cầu. Với ca nhạc, vẫn phân biệt ứng viên PCM và lời đã xác nhận.
6. Chạy VERIFY.bat, VERIFY_GUI.bat, VERIFY_DPI.bat và VERIFY_PRODUCTION.bat --output reports/rc574-windows --tests --test-shard-size 50 --timeout 900.

## Hồi quy toàn bộ và kiểm tra lại lỗi môi trường

- Lượt hồi quy trên mã nguồn RC574: `python -m pytest -q` — 5.070 đạt, 12 thất bại, 7 bỏ qua, 183,96 giây. Tất cả 12 lỗi là tiến trình con không tìm thấy package `vnvoice` (ModuleNotFoundError); thuộc các nhóm RC178, RC184, RC236, không phải lỗi hành vi menu/phục hồi RC574. `VERIFY.bat` trên Windows vốn thiết lập PYTHONPATH=src.
- Kiểm tra lại bốn tệp test bị ảnh hưởng với `PYTHONPATH="$PWD/src:$PWD" python -m pytest -q tests/test_rc178_evidence_process.py tests/test_rc184_regional_evidence.py tests/test_rc236_completion.py tests/test_rc236_hardening.py`: 30 đạt, 1 bỏ qua, 12,52 giây; không lỗi. Không sửa hoặc bỏ bài kiểm thử để làm hết lỗi import.
- Kết quả là hai lượt riêng, chưa chạy lại toàn bộ suite với PYTHONPATH đã hiệu chỉnh. Không công bố toàn bộ lượt đầu là sạch lỗi. Xem reports/rc574_full_tests.txt, reports/rc574_retest.txt và reports/rc574_targeted_tests.txt.
