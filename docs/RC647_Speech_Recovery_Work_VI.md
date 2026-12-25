# RC647 – Speech Recovery Work Consolidation

- CER: bỏ tiền tố và hậu tố khớp hoàn toàn trước khi gọi Levenshtein, giữ mẫu số là độ dài tham chiếu đầy đủ. Dùng chung hàm rút gọn với phân tích chèn/xóa.
- Nếu transcript mới không có cụm lặp liền nhau đủ điều kiện, không phân tích lại hai transcript còn lại. Giữ kết quả cũ kể cả khi vượt giới hạn phân tích.
- Dùng chung thứ tự ưu tiên phục hồi đa dấu hiệu RC630 khi phân bổ lượt TTS bổ sung cho chia vế. Không tăng ngân sách.
- 4 kiểm thử mới; 33 kiểm thử tập trung và 369 kiểm thử hồi quy chọn lọc đạt (có giao nhau). Đối chứng 3.969 cặp chuỗi, trường hợp 1.203 ký tự chỉ đưa vùng 3 ký tự vào Levenshtein. Chưa chạy VieNeu/Whisper thật, Windows 11 hoặc toàn bộ hệ thống. Chưa chứng minh tăng tốc toàn tác vụ hoặc tăng chất lượng giọng. Không đổi model, checkpoint, giao diện hoặc cấu hình cache/INT8. Đây là nâng cấp có phạm vi hẹp, chưa hoàn thành hợp nhất toàn diện kiến trúc TTS. ZIP mã nguồn không kèm model.

