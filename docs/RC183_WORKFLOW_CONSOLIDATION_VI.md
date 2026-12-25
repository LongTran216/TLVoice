# RC183 – Intelligent Workflow Consolidation
Hai đường phục hồi CTC dùng chung namespace checkpoint theo WAV, model và ngôn ngữ; khóa vùng dùng mốc mẫu PCM 16 kHz chính xác và văn bản nguyên vẹn. Mỗi đường vẫn có quy tắc chấp nhận riêng; không chuyển kết quả phục hồi thành câu mới khi có xung đột. Kết quả CTC sai kiểu được từ chối. Không bật mặc định các chế độ thử nghiệm. Không thay đổi nguồn nhận dạng hay giới hạn ngân sách. Các checkpoint CTC cũ có thể không được tái sử dụng do khóa mới và phiên bản mới.

## Danh sách tồn đọng
- RC162–169, RC173: Adaptive Chunk Planning, cache TTS, RAM/worker cần benchmark VieNeu thật; chưa khử trùng lặp dung lượng vật lý.
- RC170–171: Batch ASR, Foreground OCR, Hybrid, phân vai và chất giọng cần benchmark model thật; Foreground chưa đạt mục tiêu tốc độ.
- RC172: nghiệm thu timecode và chất lượng lồng tiếng thật.
- RC174–179: Proxy VFR, GUI Qt và audiobook Timeline cần nghiệm thu Windows; phục hồi nền phức tạp chưa nghiệm thu.
- RC176–180: worker isolation và cache bằng chứng toàn hệ thống chưa hoàn tất; cache CTC vùng chưa có chống suy luận đồng thời xuyên tiến trình.
- RC181–182: kiểm tra hồi quy toàn suite và nguyên nhân OCR gián đoạn; giữ loại bỏ nút đề xuất phương pháp.
- Portable Offline: cần build và nghiệm thu trên Windows 11 CPU-only Python 3.11, RAM 16GB.
