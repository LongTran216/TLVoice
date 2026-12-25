# RC172 – Precision Timing & Natural Dubbing

- Adaptive: thử reflow ±350 ms trước trim và trước nén khoảng lặng; giữ giới hạn 3× hiện có. Không sửa SRT/ASS đầu vào. Khi không đủ chỗ, giữ cơ chế phục hồi và báo lỗi cũ.
- Review xác minh và export dùng chung preferred_tempo, dựa trên mốc kết thúc phụ đề gốc kể cả khi mốc audio được dịch.
- timing_authority.sample_span lưu start_frame, end_frame (exclusive), sample_rate cho audio đã đo; loại trừ phần đệm số 0 được phép bỏ. Mốc ms vẫn giữ để tương thích. base_speed và combined_filter_speed là hệ số bộ lọc, không phải tốc độ phát âm thực đo. Giới hạn 3× là hệ số fit riêng, không phải tích hai bộ lọc. Chế độ strict và off không đổi.
- Không đổi cấu hình mặc định, cache cũ, dependency. Không tăng tốc độ tối đa của chế độ Adaptive.
- Các hạng mục chưa nghiệm thu: model Faster-Whisper/Sherpa/VieNeu thật, OCR foreground, DER, chất lượng lồng tiếng, GUI Windows và Portable, Adaptive Chunk Planning, cache và worker hợp nhất, proxy và timeline audiobook. Dự đoán thời lượng TTS trước tổng hợp và timecode xuyên mọi tác vụ chưa triển khai. RC173 dự kiến ưu tiên tối ưu sản xuất tài liệu.
