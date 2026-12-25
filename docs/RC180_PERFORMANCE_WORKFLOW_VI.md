# RC180 – Performance & Workflow Optimization

- Cache PCM dùng khóa liên tiến trình theo khóa nội dung FFmpeg và nguồn, kiểm tra lại sau khi chờ. Cache hit không cần khóa file. Giữ nguyên định dạng pcm-v1, checksum và điều kiện không cache AAC phục hồi.
- Đối chứng độc lập và CTC chỉ đọc mẫu PCM và chuyển float32 khi cache miss. Không đổi thuật toán hay khóa vùng hiện hữu.
- Cache sai kiểu metadata được bỏ qua; kiểm tra nguồn ngay sau hash. Không lưu cache nếu thư mục cache là symlink. Khóa chờ có thể hủy và timeout theo evidence_lock (600 giây).
- Phiên bản và tên Portable đồng bộ RC180.

Không bật thêm tính năng thử nghiệm. Chưa nghiệm thu tốc độ model thật, GUI Windows, VFR, Portable, hoặc tối ưu TTS mới. Cache PCM vẫn phải hash toàn bộ nguồn; lần miss cần khóa, không hứa tăng tốc cho tác vụ đơn lẻ. ASR checkpoint có phiên bản trong khóa nên có thể cần tính lại khi nâng cấp.
