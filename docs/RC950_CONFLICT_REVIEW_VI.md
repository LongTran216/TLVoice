# RC950 – Duyệt nội dung lời thoại phục hồi

- Tận dụng đề xuất cùng timecode của RC949, chỉ đối với câu phục hồi chưa chèn vào bảng.
- Cửa sổ duyệt dùng giao diện sẵn có: nghe nguồn, chọn/bỏ chọn toàn bộ, so sánh nội dung cũ/mới. Mặc định không chọn. Đóng cửa sổ giữ đề xuất gốc.
- Chỉ nhận đề xuất trùng chính xác nội dung và timecode của đúng một câu. Loại trùng lặp và từ chối nhiều nội dung thay thế mâu thuẫn; không sửa karaoke.
- Kiểm tra lại nguồn, trạng thái bảng và cấu hình sau khi duyệt. Không sửa trực tiếp phụ đề đã chấp nhận. Cửa sổ bổ sung hiện có vẫn là bước xác nhận cuối cùng, dùng giao dịch và lịch sử hoàn tác hiện có.
- Sửa lỗi biến state của báo cáo residual_state ghi đè snapshot bảng phụ đề.
- Không thay đổi model, ngân sách, timecode hoặc thuật toán ASR. Không tự động xác nhận nội dung chính xác.

Kiểm thử: 467 bài chọn lọc RC870–RC950 và RC99 trên Linux Python 3.13.5; 4 bài mới cho bộ lập kế hoạch đề xuất. Cú pháp main.py đã được kiểm tra. Chưa kiểm thử tương tác Qt thật của cửa sổ mới, Windows 11/Python 3.11/DPI, toàn bộ suite hoặc benchmark ASR thật. Chưa phải bản production nghiệm thu đầy đủ.
