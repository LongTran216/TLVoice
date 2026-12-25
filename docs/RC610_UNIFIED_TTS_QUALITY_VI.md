# RC610 – Unified TTS Quality Director

- Khi bật kiểm chứng toàn văn đồng thời kiểm chứng chọn lọc, dùng kết quả vừa kiểm chứng trong cùng tác vụ, sau khi phục hồi (nếu có). Không mở thêm phiên ASR chỉ để lấy lại nội dung. Vẫn đọc tín hiệu để xác định đoạn nghi vấn. Kiểm tra số hàng, thứ tự, CER và văn bản tham chiếu trước khi dùng lại.
- ASR từ chối báo cáo nếu metadata nhận diện tệp thay đổi trong lúc xử lý; đây không phải khóa chống sửa tệp bởi chương trình ngoài. Checkpoint dự án vẫn được khóa trong tác vụ.
- Lồng tiếng đã kiểm tra PCM trước ASR, không thêm lượt quét tín hiệu. Kiểm tra kết quả ASR bằng chung quy tắc với Tạo giọng; lỗi không được thay thế audio. Ngắt tác vụ được truyền tiếp thay vì coi là lỗi tạo giọng.
- Không thay đổi FP32, INT8, cache thử nghiệm, timecode hay ngưỡng phục hồi. Không cần model mới.
- Kết quả: 228 kiểm thử chọn lọc đạt trong 9.89 giây. Kiểm thử kết hợp xác nhận một lượt gọi bộ kiểm chứng thay vì hai. Chưa có số đo tốc độ/ RAM/ chất lượng thực trên VieNeu, Whisper hoặc GUI Windows. Chưa chạy toàn bộ hồi quy.
