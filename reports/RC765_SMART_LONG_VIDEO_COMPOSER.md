# RC765 — Smart Long Video Composer

## Phạm vi
- Thay tác vụ Tạo giọng độc lập bằng Ghép video & audio, giữ Clone/Thư viện, Sách & Tài liệu, audiobook, Đạo diễn truyện và backend TTS. Dock Nghe đầu ra dùng audio gần nhất trả về dưới dạng đường dẫn; không phụ thuộc widget TTS đã bỏ. Ctrl+K TTS chuyển hướng tìm Sách.
- Danh sách 1–100 clip, kéo thả Explorer, sắp xếp, xóa, mở xem; một audio lời đọc; lặp hoặc không lặp, chọn nơi lưu MP4, tránh ghi đè. Audio gốc clip bị bỏ. Mã hóa từng clip về cùng độ phân giải, FPS, codec và tỷ lệ hiển thị; nối chu kỳ; lặp bằng stream copy hình, mã hóa AAC audio một lần.
- Cấu hình 480p/15fps/CRF27/AAC80k mono/slow, 720p/24fps/CRF25/AAC96k mono/medium (mặc định), 1080p/30fps/CRF22/AAC128k stereo/medium. H.264 mặc định, H.265 tùy chọn. Tùy chỉnh 360p, ngang/dọc, FPS 10/15/24/25/30, CRF18–32, preset fast/medium/slow, contain/cover, AAC64–192k, âm lượng 0–2, mono/stereo. Tùy chỉnh thu gọn mặc định.
- Kiểm tra nguồn, xem thử tối đa 20 giây, ước tính dung lượng từ mẫu (không phải hạn mức cứng), mở kết quả; hàng đợi và hủy dùng chung. Giới hạn luồng CPU theo resource budget. Tiến trình theo trọng số giai đoạn, không phải ETA thời gian thực. Kiểm chứng thời lượng, loại trừ file nguồn bị đổi bằng metadata, phát hành tệp tạm an toàn không ghi đè; dọn tệp trung gian khi lỗi/hủy.
- Không bổ sung model hay dependency Python.

## Kiểm thử
Lượt cuối: 86 passed in 21.64s, gồm 17 kiểm thử RC765. Linux, FFmpeg 7.1.5, thiếu PySide6. Kiểm thử Qt chủ yếu qua AST/kiểm tra mã nguồn, không phải chạy UI. Kiểm thử media dùng FFmpeg thực, video tổng hợp ngang/dọc, H.264/H.265, SAR, cover, AAC, mono/stereo, preview, đổi nguồn, hủy và tránh ghi đè. Audio 8.345 s, video 8.400 s @15 fps (dưới một frame chênh lệch). RC601 test cũ cập nhật để kiểm chứng adaptive chunking còn lại ở audiobook sau khi bỏ trang TTS.

## Benchmark
Một lượt ngắn với clip testsrc2 640x360 24fps 2 giây, audio sine 12 giây, lặp 6 vòng, CPU budget 2. Đối chứng là script FFmpeg mã hóa lại toàn bộ với cùng bộ tham số, không phải RC764 (RC764 chưa có composer). Full reencode 720p: 4.869s, 1,954,702 bytes; cycle copy 720p: 2.120s, 1,945,400 bytes; small 480p: 1.514s, 823,838 bytes. Lượt benchmark lớn hơn (60 s, ba lần đo) bị timeout, không có kết quả. Không đánh đồng số liệu ngắn với hiệu năng thực tế nhiều giờ. Chưa đánh giá chất lượng chủ quan/SSIM/VMAF; cấu hình 480p/15fps thay đổi chất lượng. Tệp MP4 vẫn chứa dữ liệu video lặp theo thời lượng; không giảm dung lượng theo số vòng một cách tự động.

## Giới hạn
Một audio đầu vào mỗi job (có thể xếp nhiều job), không mix tiếng gốc, không crossfade, chưa có resume sau khi tắt ứng dụng. Không có hard cap dung lượng. B-frame tắt để đơn giản hóa cắt theo packet; có thể kém hiệu quả nén hơn mã hóa có B-frame. Dữ liệu HDR chưa tone-map chuyên dụng. Ước tính dung lượng không bảo đảm với video đa cảnh; codec HEVC cần bộ giải mã phù hợp. Kiểm tra metadata không phải hash đầy đủ. Chưa test Windows 11/NTFS/DPI, video nhiều giờ và model thực; chưa hồi quy toàn bộ; source ZIP không gồm runtime/model offline đầy đủ.
