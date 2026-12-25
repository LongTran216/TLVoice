# RC178 – Backlog Completion & Production Hardening

## Hoàn thiện thực tế
- ASR evidence cache: khóa liên tiến trình theo 256 stripe SHA-256, kiểm tra lại cache sau khi chờ, hỗ trợ hủy và timeout 600 giây. Khóa OS tự nhả khi tiến trình kết thúc; file khóa không xóa để tránh mất tính loại trừ. Nếu không tạo/khóa được do lỗi I/O, suy luận thường không ghi cache. Trình quản lý model hiện có vẫn được dùng trước khóa cache trên miss. Cache hit không cần admission model.
- Các tiến trình phải dùng cùng checkpoint_dir và cùng khóa nội dung mới chia sẻ kết quả. Đây không phải bộ điều phối RAM/CPU liên tiến trình toàn diện. Có thể chờ lâu khi hai khóa nội dung khác nhau cùng stripe; thêm I/O kiểm tra fingerprint trên miss. Chưa đo Faster-Whisper/Sherpa thật. Cache ASR có version trong fingerprint, nên nâng cấp có thể làm cache cũ miss (không xóa dữ liệu).
- Audiobook: manifest audiobook.json của lần xuất hoàn thành có chapter_timeline, duration_seconds, và duration_seconds từng chương. Mốc start_ms/end_ms là thời lượng cộng dồn của các file chương theo thứ tự xuất, không gồm khoảng nghỉ do player tự thêm. Chỉ tạo timeline khi đo được thời lượng hợp lệ; lỗi đo có timeline_warning. Không có GUI timeline, không ghép file, không thay đổi audio gốc. Không tạo timeline hoàn thành giả khi job lỗi/tạm dừng.
- Portable candidate: thống nhất tên RC178; kiểm tra hai file ONNX Turbo trong cùng snapshot, không chấp nhận file trỏ ra ngoài gói. Chỉ kiểm tra tồn tại/không rỗng, không kiểm tra tính hợp lệ ONNX, codec assets hoặc inference. Có thể cần chuẩn bị cache HF SDK đầy đủ trước build. Không thay đổi mặc định thuật toán thử nghiệm.

## Sử dụng
Các cải tiến cache và manifest chạy tự động khi dùng đường cache/ xuất audiobook tương ứng. Kiểm tra Windows: `VERIFY_PRODUCTION.bat --output reports\acceptance-rc178 --tests`. Thêm `--models --speech D:\Test\speech.wav --model small` để thử engine thật. Kiểm tra Portable bằng `BUILD_PORTABLE.bat -FFmpegBin C:\ffmpeg\bin` theo README portable; vẫn là candidate.

## Tồn đọng
Proxy Timeline Switching và GUI Audiobook Timeline chưa triển khai. Worker isolation toàn hệ thống, cache xuyên các loại bằng chứng, native model acceptance, benchmark Batch ASR/Foreground/Hybrid, DER phân vai, chất lượng lồng tiếng và phục hồi nền phức tạp, benchmark Adaptive Chunk Planning và Content Cache, GUI Windows và Portable Offline vẫn chưa nghiệm thu. Không đánh dấu hoàn thành hoặc bật mặc định tính năng thử nghiệm khi chưa có chứng cứ.
