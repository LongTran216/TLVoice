# RC213 – Advanced Caption Effects & Responsive UI

Trong Video & Lồng tiếng → Thiết kế chữ → Viền và hiệu ứng, chọn Bề mặt, Màu hiệu ứng và Chuyển động độc lập. Neon Glow dùng viền màu và blur; 3D Depth dùng bóng màu có hướng (không phải mesh 3D); Cinema Halo dùng bóng màu mềm; Ink Contrast tăng độ tương phản. Mặc định giữ kiểu cũ. Màu HEX #RRGGBB. Xuất ASS hoặc ghi cứng để giữ hiệu ứng.

Mỗi câu vẫn là một sự kiện ASS, không nhân đôi lời thoại. Tính lề neo và xuống dòng có dự phòng bề mặt. Ô lựa chọn trong form hiệu ứng được phép co giãn. Không thay đổi TTS, phân vai hoặc timecode.

Kiểm thử FFmpeg/libass xuất khung hình thật cho cả 5 bề mặt và xác nhận các khung hình khác nhau. Kiểm thử đọc lại ASS có karaoke và chuyển động. Preview Qt dùng viền và drop shadow gần đúng, không bảo đảm giống từng pixel libass. Chưa nghiệm thu Windows/DPI, chưa chạy toàn suite. Hiệu ứng glow là blur/viền/bóng ASS một lớp, không phải glow nhiều lớp hoặc 3D thật. Chưa có gradient từng ký tự, glitch, tracking, keyframe từng câu hoặc word timing thực. Các tồn đọng RAM, cache, model manager, phân vai vẫn giữ nguyên.
