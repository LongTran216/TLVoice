# RC191 – Precision Recognition Completion (incremental)

- Dùng AudioFingerprintSession trong thư mục PCM tạm riêng của mỗi lượt nhận dạng. SHA-256 dùng chung giữa các khóa primary, gap, recall, independent, CTC và omission nếu cùng file và metadata không đổi. Không chia sẻ fingerprint giữa các tác vụ; file ngoài thư mục tạm luôn đọc lại. Kiểm tra hủy cả khi cache hit, kiểm tra device/inode/size/mtime/ctime trước và sau đọc. Metadata không phải bằng chứng chống sửa file có chủ đích; chỉ áp dụng cho PCM riêng do tác vụ quản lý.
- Khóa vẫn bao gồm SHA-256 nội dung, metadata model, tham số, phiên bản ứng dụng và engine. Phiên bản mới vẫn vô hiệu hóa khóa cũ theo chính sách sẵn có. Không thay đổi thuật toán ASR/OCR/CTC, ngưỡng kiểm chứng hoặc timecode.
- Telemetry: pcm_hash_reads, pcm_hash_hits, pcm_hash_bytes.
- Benchmark Linux Python 3.13, file tổng hợp 32 MiB, 4 lần hash, 5 lượt, median 119.585 ms (không tái sử dụng) / 30.893 ms (session); digest giống nhau. Không phải benchmark toàn tác vụ hoặc model thật.
- 157 test chọn lọc đạt (11.18s), trong đó 5 test mới. Chưa chạy full suite, Windows/GUI/real model. Foreground OCR, adaptive batch, OCR gián đoạn, worker tự phục hồi và điều phối liên tiến trình, Portable worker, VFR, phục hồi nền phức tạp vẫn tồn đọng. Tiếp theo RC192 Speaker Director; không bật mặc định tính năng thử nghiệm khi chưa nghiệm thu.
