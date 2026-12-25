# RC885 – Đồng bộ karaoke

Preview dùng thời lượng ASS làm tròn vào trong và trọng số từ chung với xuất ASS. Tô từng từ bắt đầu tại biên từ, quét màu xấp xỉ theo ký tự Unicode, không chia đôi surrogate pair. ASS chuyển từ màu secondary sang primary, vì vậy từng sự kiện karaoke dùng màu highlight làm primary và màu chữ thường làm secondary. Nếu số centisecond nhỏ hơn số từ thì xuất chữ thường. Không đổi timecode nguồn.

Kiểm thử: 292 bài hồi quy được chọn; bổ sung một bài FFmpeg đối chứng màu thật, nhóm RC885 cuối cùng 7/7. Chưa kiểm tra Qt/Windows, sweep không khớp từng pixel, không sử dụng timestamp ASR thật. Không thay đổi engine nhận dạng.
