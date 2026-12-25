# RC641 – Repair Batch Resource Admission

Hợp nhất phạm vi xin tài nguyên cho pha tạo lại TTS trong Lồng tiếng và Tạo giọng dài. Lồng tiếng giữ một scope cho cả lô ứng viên, nhả trước ASR đối chứng. Tạo giọng dài chỉ xin scope khi gặp ứng viên còn hợp lệ. Không thay đổi ngân sách 20 lượt, giọng, tốc độ, thuật toán chấp nhận, hoặc cấu hình cache/INT8. Scope kéo dài qua hậu xử lý của lô, có thể tăng thời gian chờ tác vụ khác; không giữ đồng thời hai model theo thiết kế. Kiểm thử chọn lọc 417 đạt; chưa benchmark model thật/Windows 11.

Kiểm thử mới: thứ tự TTS/ASR và không xin scope khi không có lỗi, cho cả hai workflow. Xem reports/rc641_selected_tests.log.
