# RC939 – Evidence Identity & Cross-Interval Conflict Gate

Kế thừa RC938, sửa ba vấn đề trong nhánh phục hồi bổ sung:

- Dùng định danh nội dung NFC và chuẩn hóa khoảng trắng, bảo toàn ranh giới từ, dấu câu và chữ hoa/thường. Ví dụ `1.5` khác `15`, `now here` khác `nowhere`. Không cộng số lượng bản sao thành chứng cứ độc lập.
- Xếp nhóm theo thời điểm hiển thị đã được xác minh, không theo thời điểm bắt đầu đoạn thô. Chỉ sử dụng biên từ để thu hẹp khoảng nếu dữ liệu xác suất và biên từ hợp lệ; nếu không, dùng biên đoạn.
- Nếu ứng viên thay thế mạnh có một nội dung mạnh khác ở khoảng chồng lấn nhưng không trùng timecode, giữ giả thuyết gốc và báo xung đột. Không ngăn thay thế vì khoảng chỉ tiếp giáp, bản sao cùng nội dung hoặc ứng viên có điểm dưới ngưỡng. Giữ ngưỡng RC937–938.

Kiểm thử: 18 bài trực tiếp RC936–939 (8 bài mới); 422 bài hồi quy chọn lọc, không thất bại. Lệnh chạy từ thư mục VNVoice:

`PYTHONPATH=src python -m pytest -q tests/test_rc8[7-9][0-9]*.py tests/test_rc9[0-3][0-9]*.py tests/test_rc99*.py`

Xem reports/rc939_regression.log. Các tình huống tích hợp dùng ASR giả lập; không phát sinh thêm lượt ASR trong các ca mới. Chưa chạy toàn bộ suite hoặc Windows/DPI; chưa đo WER/CER, model thật, RAM hay tốc độ ASR đầu cuối. Không thiết lập nguồn gốc độc lập giữa nhiều lượt suy luận, chưa tự nhận dạng vùng xung đột hoặc xử lý giọng nói chồng nhau. Việc giữ dấu câu/chữ hoa có thể tăng số cảnh báo cần duyệt; việc chặn thay thế khi có chồng lấn là lựa chọn bảo thủ, không xác nhận giả thuyết gốc đúng. Kiểm tra ứng viên chồng lấn có thể tăng chi phí CPU khi số giả thuyết lớn. Không cần model hoặc thư viện mới. ZIP mã nguồn không kèm runtime/models.
