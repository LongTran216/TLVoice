# RC940 – Targeted Acoustic Verification

Kế thừa RC939. Trong chế độ phục hồi Chuyên sâu (mode=deep), sau các lượt phục hồi ưu tiên, hệ thống có thể kiểm tra lại một nhóm xung đột mà câu đang giữ thực sự tồn tại trong kết quả. Dùng PCM gốc liên tục, đệm tối đa 600 ms mỗi phía, beam_size=1 thay cho beam từ 6 trở lên của lượt chính/đối chứng gốc. Tối đa một lượt, ngữ cảnh không quá 5 giây, dùng chung ngân sách còn lại; không tăng giới hạn. Không chạy ở chế độ khác. Thứ tự chọn theo thời điểm, không phải mức nghiêm trọng.

Chỉ báo ủng hộ một giả thuyết nếu một kết quả đủ điểm từng từ (tối thiểu 0,90) trùng nội dung chuẩn hóa và timecode của giả thuyết. Nếu nhiều kết quả mạnh hoặc không có kết quả khớp, báo chưa đủ căn cứ. Lỗi giải mã được ghi nhận, lượt đã cấp vẫn tính vào ngân sách, hủy tác vụ được truyền tiếp. Không thay đổi cue, không xóa cảnh báo xung đột. Đây là giải mã khác cấu hình cùng model, không phải chứng cứ độc lập. Lượt xác minh chưa lưu checkpoint riêng, có thể lặp ở phiên sau. Ngưỡng và lựa chọn greedy chưa hiệu chỉnh thực nghiệm.

Kiểm thử: 5 bài mới, tổng 427 bài hồi quy chọn lọc đạt (23,81 giây). Xem reports/rc940_regression.log. Tất cả ca ASR mới dùng model giả lập. Lệnh: `PYTHONPATH=src python -m pytest -q tests/test_rc940_conflict_verification.py tests/test_rc8[7-9][0-9]*.py tests/test_rc9[0-3][0-9]*.py tests/test_rc99*.py`.

Chưa benchmark WER/CER, tốc độ model thật, RAM, toàn bộ suite, Windows/DPI; chưa tự giải quyết xung đột, chưa xử lý nhiều người nói chồng nhau. Chi phí thực tế có thể tăng khi có xung đột, dù giới hạn tổng không tăng. Không cần model hay thư viện mới. ZIP mã nguồn không kèm runtime/models.
