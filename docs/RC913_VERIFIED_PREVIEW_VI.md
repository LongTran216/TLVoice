# RC913 – Kiểm chứng mẫu xuất

Mẫu xuất được liên kết với metadata nhận dạng tệp video, audio, nhạc nền và MP4 mẫu. Thay đổi hoặc xóa tệp làm mẫu mất hiệu lực. Khi nhấn Xem mẫu hoặc tiếp tục phát mẫu đã nạp, kiểm tra lại nguồn; yêu cầu tạo mẫu mới nếu không còn hợp lệ. Giữ nguyên giao diện RC912, không thêm Timeline/waveform, không thêm model.

Kiểm thử: 313 ca chọn lọc đạt trong 14.09 giây, gồm 10 ca RC913 và xuất mẫu thật bằng FFmpeg. Nhóm media mở rộng không hoàn tất trong giới hạn thời gian. Chưa kiểm tra Qt/Windows 11 (thiếu PySide6), chưa benchmark ASR. Nhận dạng thay đổi dựa trên metadata tệp, không băm toàn bộ nội dung; không giám sát liên tục trong lúc phát và không bảo đảm phát hiện mọi thay đổi cố ý giữ nguyên metadata. Không công bố nghiệm thu toàn bộ.
