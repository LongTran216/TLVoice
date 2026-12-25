# RC884 – Đồng nhất hiển thị phụ đề

RC883 dùng font đậm trong Preview ngang và đo chữ Qt, trong khi ASS xuất font thường. RC884 giữ nguyên font xuất, đồng bộ font thường trong Preview, cửa sổ thiết kế, đo dòng và kiểm tra vùng an toàn.

Chuyển động Preview dùng cùng biên centisecond làm tròn vào trong như ASS. Ví dụ câu 1–309 ms có thời lượng ASS 290 ms, không kích hoạt hiệu ứng yêu cầu 300 ms. Không đổi timecode gốc. Chưa đồng bộ toàn bộ karaoke hoặc khoảng hiển thị cue, chưa kiểm chứng Qt thực tế.

Kiểm thử: 180 ca nhóm chọn lọc, gồm 8 ca mới và đối chứng FFmpeg pixel cho cue ngắn. Nhóm rộng hơn bị timeout, không được tính là đạt. Chưa nghiệm thu Windows/PySide6, chưa benchmark ASR.
