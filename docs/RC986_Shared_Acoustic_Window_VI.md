# RC986 — Shared Acoustic Window Reader

Dựa trên RC985. Hai đường đối chứng giọng (GUI bridge và CLI) dùng chung bộ đọc WAV PCM16 mono 16 kHz. Xác minh layout, ánh xạ chỉ đọc, chuyển cửa sổ sang float32 độc lập và chuẩn hóa tại chỗ; kiểm tra hủy trước và sau. Không giữ view của mapping sau khi đóng. Hash embedding dùng buffer liên tục thay vì tạo bytes. Nguồn phải bất biến trong lúc đọc; GUI sử dụng WAV riêng, CLI giữ kiểm tra chữ ký nguồn hiện có.

Không đổi model/ngưỡng. Không mở rộng sang toàn bộ ASR hoặc Sherpa diarization. Benchmark tổng hợp chỉ đo đọc cửa sổ, không đo RSS hay suy luận. Windows/Qt/DPI/model thật chưa kiểm thử. Xem reports/rc986_*.log. 32 bài trực tiếp, 98 hồi quy (có trùng).
