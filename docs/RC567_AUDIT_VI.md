# RC567 – Intelligent Media Export Optimization (candidate)

Nền: ZIP RC566. Không thêm model, dependency hoặc tùy chọn UI.

- Nhánh `render_video` phối âm có tiến trình hoặc giới hạn theo video: dùng cùng metadata `probe_video` để lấy số track âm thanh và thời lượng; bỏ một tiến trình ffprobe. Giữ giới hạn thời lượng 0 < d < 12 giờ, quy tắc mix với nguồn không tiếng và xác minh đầu ra.
- Luồng đọc tiến trình FFmpeg vẫn hút hết stdout, nhưng chỉ đưa `out_time=` vào queue khi có callback; luôn gửi sentinel khi kết thúc. Giữ hủy tác vụ và công bố nguyên tử.
- Stream Copy đã có từ bản trước, không thêm một pipeline encode khác. Chỉ burn phụ đề mới cần encode hình ảnh trong hàm này; không thay đổi encoder hoặc cấu hình âm thanh.
- Benchmark native tổng hợp 3 giây 320x180 (7 lượt mỗi nhánh): trung vị đọc metadata 135.43 -> 66.22 ms, hash SHA256 luồng video copy bằng nhau. Không phải benchmark toàn tác vụ hoặc Windows.
- 237 đạt, 1 bỏ qua trên nhóm test mở rộng; riêng nhóm TTS/dubbing 111 đạt (có trùng nhóm mở rộng). Chưa hoàn thành hồi quy toàn bộ RC566/567. Không có nghiệm thu GUI/DPI, RAM và model thật trên Windows 11.

Chi tiết: reports/RC567_TESTS.txt, reports/RC567_BENCHMARK.json. Không xóa test cũ.
