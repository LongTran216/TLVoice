# RC620 – TTS Recovery Integrity

- Tạo giọng dài: chụp metadata audio gốc trước khi phục hồi và ứng viên trước ASR; kiểm tra lại ngay trước thay thế. Nếu phát hiện thay đổi, giữ file hiện tại và báo `audio changed; kept current`. Đây không phải khóa chống ghi đồng thời tuyệt đối; không xác minh thay đổi trước thời điểm chụp metadata.
- Đọc truyện: báo cáo ASR chọn lọc sai thứ tự, CER âm/NaN hoặc sai văn bản tham chiếu bị từ chối. Vẫn tương thích báo cáo cũ thiếu expected.
- Không đổi engine, ngưỡng phục hồi, hoặc cấu hình cache. Không thêm model.
- Kiểm thử: 304 passed in 20.67s. Sáu trường hợp mới, model giả lập. Chưa nghiệm thu Windows, model thật, toàn bộ hệ thống hoặc benchmark tốc độ.
- Phạm vi còn lại: hợp nhất kiểm chứng lồng tiếng, phát âm và ngắt nghỉ, nghiệm thu cache/INT8.
