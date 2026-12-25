# RC215 – Unified TTS & Audio Production

- Tái sử dụng clip và số mẫu đã xác minh theo khóa checkpoint trong cùng tác vụ, kể cả clip vừa tổng hợp; giữ nguyên khóa checkpoint và override riêng theo ID câu.
- Kiểm tra dấu vân tay metadata checkpoint mượn trước khi dùng lại và trước khi trả báo cáo hoặc xuất WAV. Không ghi đè đầu ra nếu phát hiện thay đổi. Đây không phải khóa liên tiến trình hoặc hash toàn nội dung.
- Kiểm tra hủy trong vòng đọc mẫu WAV; không biến InterruptedError thành cache miss.
- Báo cáo base_cache_hits và base_task_reuses. Không thay đổi thuật toán fit, giọng, hiệu ứng phụ đề hoặc ngưỡng RAM.
- Hồi quy chọn lọc: 193 đạt, 21.12s; 3 test mới. WAV thật, không suy luận VieNeu thật. Chưa kiểm tra Windows/Qt hay toàn suite.
- Tồn đọng: cache quota toàn cục, namespace phiên bản model TTS, tự phục hồi RAM, khóa liên tiến trình, benchmark TTS thật, căn khớp/ngữ cảnh người nói, GUI/DPI, hiệu ứng từng từ, Portable Windows. RC216 ưu tiên cache và RAM recovery.
