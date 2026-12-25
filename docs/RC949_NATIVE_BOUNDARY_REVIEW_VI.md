# RC949 – Kiểm chứng biên gốc và đề xuất sửa nội dung

- Kiểm tra biên từng từ trước làm tròn ms trong nhánh xác minh xung đột. Sai số số học 1e-7 ms được dung thứ; không dung thứ từ thực sự cắt biên.
- Đề xuất thay nội dung chỉ khi kết quả xác minh ủng hộ đúng một nội dung thay thế cùng timecode, có đúng một cách viết gốc tương ứng. Lưu expected_text, replacement_text, source và requires_review. Không tự áp dụng.
- Báo cáo giao diện hiện tối đa ba đề xuất, mỗi nội dung giới hạn 120 ký tự; dữ liệu đầy đủ trong báo cáo.
- Không tăng ngân sách ASR, không thêm model.
- Kiểm thử: 28 bài nhóm xác minh, 463 hồi quy chọn lọc (Linux Python 3.13.5). Chưa đo ASR thật, WER/CER, Windows Python 3.11, DPI hoặc toàn suite.
- Chưa có nút áp dụng đề xuất riêng, chưa tự sửa nội dung, chưa đồng thuận model độc lập.
