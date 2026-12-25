# RC216 – Global Cache Safety & Audio Guidance

- Dùng chung guard dọn cache PCM và ASR/evidence (bao gồm embedding Sherpa qua prune_cache). Kiểm tra fingerprint lstat trước khi xóa, từ chối symlink ở root và thư mục con, giữ mục active và tệp không thuộc mẫu cache.
- Quota từng cache giữ nguyên; chưa có quota toàn hệ thống, khóa đọc xuyên tiến trình hoặc tự phục hồi RAM. Kiểm tra metadata và unlink không nguyên tử; vẫn có race giữa hai thao tác. Không xóa checkpoint dự án hoặc thư viện giọng.
- Tooltip mixer: sidechain 20/300 ms, mục tiêu -16 LUFS, fade bản phối cuối. Không đổi filter hay ngưỡng RAM.
- 33 test mục tiêu và 149 test hồi quy mở rộng (có giao nhau) đạt. Chưa kiểm thử toàn suite, GUI Windows hoặc AI model thật.
