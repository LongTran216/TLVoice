# RC625 – Phân đoạn theo ngữ cảnh

- Bảo vệ cụm ngày/giờ có từ dẫn, số và đơn vị nhận diện được, kể cả dạng đã chuẩn hóa.
- Giữ nguyên ký tự không phải khoảng trắng sau tiền xử lý; không tự suy đoán tên riêng.
- Ưu tiên giới hạn độ dài khi cụm quá dài; không thay đổi engine hoặc tốc độ.
- Áp dụng cho semantic/adaptive, không thay đổi lồng tiếng từng cue hoặc chế độ chia cơ bản.
- Phiên bản chính sách thay đổi; checkpoint cũ có thể không được tái sử dụng, kể cả cấu hình phát âm của workflow. Không xóa dữ liệu cũ.
- 218 kiểm thử chọn lọc đạt; 14 trường hợp mới, gồm 12 nhóm thử mỗi nhóm 29 vị trí ranh giới. Chưa kiểm tra VieNeu/Whisper thật, GUI Windows, tốc độ hoặc chất lượng nghe. INT8/cache thử nghiệm giữ nguyên.
