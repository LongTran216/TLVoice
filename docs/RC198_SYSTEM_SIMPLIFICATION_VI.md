# RC198 – Tinh giản hệ thống

- Dùng lại khóa liên tiến trình ASR/CTC cho embedding Sherpa. Đọc cache trước khóa và kiểm tra lại sau khóa; không công bố cache nếu khóa không khả dụng. Khóa theo nhóm, có thể chờ tối đa 600 giây. Không thay đổi quy tắc phân cụm.
- Hash trực tiếp buffer PCM liên tục thay vì tạo bản sao bytes.
- Chi tiết batch: đếm trạng thái một lần, tiêu đề hai dòng, đường dẫn đầy đủ trong tooltip.
- Không xóa module cũ hoặc tắt kiểm chứng chất lượng khi chưa có bằng chứng.

## Tồn đọng
Điều phối tài nguyên xuyên tiến trình toàn hệ thống, tự phục hồi RAM, Portable worker, quota cache chung, Adaptive Batch ASR, Foreground OCR, DER Sherpa, VieNeu native, Proxy VFR, giao diện Windows và nghiệm thu model thật vẫn chưa hoàn thành. Cache embedding chỉ áp dụng tinh chỉnh, quota mềm; không đảm bảo tránh suy luận lặp khi khóa không khả dụng hoặc cache bị dọn. Chưa kiểm thử toàn suite hoặc GUI thực tế.
