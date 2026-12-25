# RC997 – Model Failure Isolation

Nguồn RC996. Tác vụ Whisper/RapidOCR bị hủy hoặc lỗi trước khi sử dụng model không làm mất lease đang nóng và không gia hạn lease. Nếu đã có hoạt động acquire (hit/load) trong tác vụ, lỗi vẫn giải phóng cache. Cache mới import trong quá trình thực thi cũng được dọn nếu có lỗi. Các điều kiện reclaim lúc vào tác vụ, TTL, khóa MODEL_LOCK và chính sách bộ nhớ không đổi.

Kiểm thử giả lập hai engine: lỗi cache-only và preflight không làm tăng số lần nạp tiếp theo (2 → 1 trên chuỗi kiểm thử); lỗi sau acquire vẫn nạp lại (2 lần). 106 kiểm thử hồi quy đạt (7,22 giây). Không đo RAM, thời gian nạp model thật, Windows/Qt/DPI, WER/DER hoặc toàn bộ suite. Không thay đổi model hay dependency. Đây là cải tiến vòng đời model, chưa hoàn thành điều phối toàn hệ thống.
