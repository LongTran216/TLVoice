# RC627 – Recovery Content Balance

Cả retry_reviewed_chunks và review_dubbing dùng recovery_content_guard sau khi CER giảm, cùng model ASR, nội dung nhận dạng không rỗng. So sánh độ dài chuẩn hóa của transcript trước/sau với văn bản tham chiếu. Từ chối ứng viên nếu thiếu hoặc thừa ròng tăng ít nhất max(3, ceil(10% số ký tự tham chiếu)). Báo cáo ghi retry_guard; giữ nguyên audio cũ. Báo cáo mới có missing_length/excess_length. Báo cáo legacy thiếu observed của bản cũ giữ chính sách trước. Không thay đổi xác thực tín hiệu, timecode, model, cache hay UI. Đây là heuristic độ dài, không phải số lỗi xóa/chèn thực tế, không phát hiện mọi trường hợp lặp/thiếu; có thể từ chối ứng viên thực sự tốt hơn khi ASR nhận dạng sai. Ngưỡng chưa hiệu chỉnh model thật.

9 ca kiểm thử mới; 578 ca chọn lọc đạt (17.04 s), bao gồm các ca mới. Chưa nghiệm thu Windows GUI, VieNeu/Whisper thật hoặc toàn bộ suite. Không tăng tốc trực tiếp inference. INT8 và cache thử nghiệm chưa nghiệm thu.
