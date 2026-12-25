# RC228 – Intelligent TTS & Audio Director

Nguồn: RC227. Phiên bản 18.0.6rc228. Không thêm dependency, không đổi engine, model, giới hạn tempo hoặc mặc định chế độ căn khớp.

## Triển khai
- Cache audio đã fit: chỉ giải mã/kiểm tra một lần trên bản sao riêng được dùng, thay vì kiểm tra cả file cache và bản sao. Vẫn đối chiếu checksum SHA-256, giới hạn tốc độ, format, nội dung PCM và số mẫu vượt khung. Không bỏ kiểm tra nguồn/FFmpeg. Tiết kiệm một lượt giải mã WAV trên cache hit hợp lệ, không phải tiết kiệm một lượt suy luận TTS.
- Kiểm tra hủy trong vòng quét, sao chép khoảng đệm, xử lý khoảng lặng, kiểm tra mẫu audio fit/retry và đối chứng. Phát hiện đọc thiếu mẫu khi xử lý PCM hoặc ghép cuối; từ chối xuất audio nếu thiếu mẫu. Không tự cắt lời thoại. Giữ chính sách bỏ khoảng lặng PCM bằng 0 và dung sai đuôi zero đã có.
- Từ chối NaN/vô hạn ở timecode cả tuyến audio-only trước suy luận. Giữ nguyên chế độ off (cho phép chồng giọng nếu được chọn) và các chế độ căn chỉnh khác.
- Với tác vụ có checkpoint, theo dõi dấu vân tay metadata mẫu giọng đã đăng ký khi truy xuất cache, trước khi lưu cache và trước khi trả kết quả/ghi đè WAV. Không thay đổi khóa checkpoint để bảo toàn cache hiện có. Đây không phải khóa liên tiến trình, không bảo đảm phát hiện thay đổi nội dung giữ nguyên metadata hoặc thay đổi bản ghi DB đồng thời; chưa mở rộng sang mọi tác vụ TTS không checkpoint.
- Báo cáo thời lượng hiển thị số câu tổng hợp base mới, cache hit, tái sử dụng base trong tác vụ, câu bỏ đệm, câu rút khoảng lặng. Không tính các lần suy luận phục hồi theo cụm/đối chứng vào synthesized_cues. Số liệu giữa hai lần chạy có thể khác trong khi kết quả timecode giống nhau.

## Kiểm thử
109 test chọn lọc đạt, 8.78s, Linux Python 3.13.5; WAV/FFmpeg thật, TTS mock trong các test mới; 8 test RC228 (tham số hóa). Test cũ kiểm tra nội dung report được sửa để so sánh hàng timecode và thống kê cache riêng, không đòi thống kê cache của hai lần chạy giống nhau. Xem reports/rc228_selected_tests.txt.

## Tồn đọng / tiêu chí nghiệm thu
- Chưa thay đổi thuật toán reflow, chất lượng giọng, tái tạo theo cụm, model TTS hay giới hạn tài nguyên; chưa triển khai tối ưu tốc độ suy luận hoặc cache fit dùng chung toàn cục, namespace model TTS, phối hợp CPU/RAM sâu, kiểm tra model thật, quét thủ công/đối chiếu thư viện khỏi GUI, tự phục hồi batch/audiobook.
- Cần benchmark trên Windows 11 CPU-only RAM 16GB: cùng video/model/voice/tempo; so cold/warm RTF, thời gian fit và synthesis riêng, peak RSS/RAM, lỗi chồng giọng và độ lệch timecode, ASR disagreement/CER, nghe đối chiếu chất lượng. Chưa chạy toàn bộ suite, nghiệm thu GUI/DPI và Portable Offline. Không công bố phần trăm tăng tốc.
- RC229: thống nhất điều phối tác vụ, checkpoint/resume, tài nguyên, bảo toàn các nâng cấp RC225–228 và giải quyết tồn đọng song song. RC230: benchmark và nghiệm thu phát hành.
