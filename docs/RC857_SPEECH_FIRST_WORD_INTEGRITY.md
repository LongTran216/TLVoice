# RC857 — Speech-First Word Evidence Integrity

Kế thừa RC856. Bộ nhận dạng Speech-First áp dụng cùng valid_word_evidence cho kết quả trực tiếp và checkpoint đã đọc được. Kiểm tra nội dung, trình tự, độ tin cậy, timecode và phạm vi cửa sổ. Nếu không hợp lệ, bỏ danh sách từ, giữ nội dung và biên đoạn; không tự tạo timecode mới. Checkpoint cũ được lọc khi đọc, không ghi đè. Kết quả mới được lọc trước khi lưu. Không thay đổi schema, không bổ sung model.

Kiểm thử: 10 trường hợp mới (5 loại dữ liệu x 2 đường trực tiếp/cache), 223 kiểm thử chọn lọc đạt. Lệnh: PYTHONPATH=src python -m pytest -q tests/test_rc857* tests/test_rc94_speech_first.py tests/test_rc85[0-6]* tests/test_rc83[5-9]* tests/test_rc84[0-9]* tests/test_rc82[0-9]*.

Giới hạn: không xác minh độ chính xác âm học, không sửa biên đoạn sai, không kiểm chứng ASR thật hoặc Windows GUI. Quy tắc nghiêm ngặt có thể bỏ timecode từ chồng lấn tự nhiên, kể cả dấu câu có thời lượng 0. Giữ nguyên kiểm tra cấu trúc checkpoint hiện có; checkpoint không đọc được vẫn cần xử lý lại. Preview và Xuất không thay đổi. Chưa phải gói portable chứa model/runtime.
