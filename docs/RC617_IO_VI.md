# RC617 – Inventory & Checkpoint I/O Streamlining

- Mỗi mục inventory được stat một lần để xác định loại và metadata, thay vì is_file rồi stat; resolve vẫn có thể thêm truy vấn. Giữ nguyên cấu trúc profile, hash engine và kiểm tra trước khi công bố. Mục biến mất hoặc liên kết hỏng làm inventory không hợp lệ.
- Sao chép seed 1× theo block 1 MiB có kiểm tra hủy; bỏ SHA-256 của bản sao vì kết quả trước đây không được sử dụng. Không bỏ xác thực mẫu giọng, kiểm tra PCM hoặc công bố không ghi đè.
- 281 kiểm thử chọn lọc đạt trong 20,11 giây, gồm các kiểm thử FFmpeg và inventory giả lập. Chưa benchmark VieNeu/Whisper thật, Windows GUI, hồi quy toàn bộ hoặc wall time inventory thực tế. Không thay đổi INT8 hoặc chính sách cache thử nghiệm.
