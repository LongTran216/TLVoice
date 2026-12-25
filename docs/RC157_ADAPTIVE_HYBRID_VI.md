# RC157 – Adaptive Hybrid Intelligence & Dubbing Reflow

## Sử dụng
- Giải nén vào thư mục riêng; sử dụng INSTALL.bat, VERIFY.bat và RUN.bat như các bản trước. Không thêm dependency bắt buộc.
- Trong Lồng tiếng, chọn **Thông minh · tự cân bằng câu dài (≤ 3×)**. Giữ cache giọng hợp lệ. Dùng Kiểm tra thời lượng TTS để xem câu nào cần tăng tốc hoặc dịch mốc audio trước khi xuất.
- RC156 dừng nếu đoạn 2,23 s chỉ có 0,60 s (cần 3,72×). RC157 thử mượn thời gian từ vùng lân cận bằng lịch audio riêng, mỗi mốc bắt đầu dịch tối đa 350 ms. Không thay đổi file phụ đề. Ưu tiên chừa biên an toàn 5% dưới tốc độ 3× nếu lịch khả thi.
- Trường hợp các câu sát nhau hoặc không có đủ tổng thời gian, RC157 vẫn có thể từ chối xuất. Có thể chỉnh bản dịch/timecode thủ công hoặc dùng Timecode tuyệt đối với nguy cơ giọng quá nhanh. Không tự cắt âm tiết hay tự sửa nội dung.
- Căn khớp An toàn, Tùy chỉnh, Timecode tuyệt đối và Tắt giữ chính sách cũ. Chỉ Thông minh được tự cân bằng.
- Báo cáo review/render có `original_start_ms`, `start_ms`, `shift_ms`; nghe lại các câu dịch mốc hoặc tăng tốc. Mốc phụ đề gốc không bị sửa.

## Hybrid
Khi phục hồi OCR–ASR được bật, SenseVoice xác minh các vùng đề xuất trước. Chỉ những vùng có sự kiện speech và nội dung chuẩn hóa khớp chính xác mới được chuyển sang Paraformer. Vùng bị loại không thể được chấp nhận theo quy tắc hai engine cũ, vì vậy bỏ qua lượt suy luận này không hạ tiêu chí chấp nhận. Báo cáo `recovery_budget` có `paraformer_planned`, `paraformer_skipped`, `paraformer_skipped_visual_indices`. Giữ cơ chế ngân sách, cache evidence và xác minh speaker/CTC như trước.

## Giới hạn
Mẫu thử FFmpeg sử dụng tín hiệu tổng hợp, không phải giọng VieNeu thực tế. Không bảo đảm mọi video khớp được hoặc giọng tự nhiên ở 3×. Chưa đo tốc độ model thật. Unified Evidence Cache toàn hệ thống, Worker Isolation, định tuyến nguồn tự động toàn bộ và cải tiến phát hiện sự kiện OCR tiếp tục là tồn đọng; không tuyên bố đã hoàn tất.
