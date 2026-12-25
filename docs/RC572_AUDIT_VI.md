# RC572 – Exact Region Pipeline Consolidation

## Thay đổi
- `recognize_region` dùng cùng khóa checkpoint `cue-review-v1` với `recognize_cue_regions` khi có checkpoint_dir. Cùng PCM, tọa độ mẫu, model, phiên bản engine, ngôn ngữ, beam, glossary và chính sách mới được tái sử dụng. Hit không gọi acquire/Whisper. Không thay đổi checkpoint point-speech-v1 hay gap-packed-v2 vì hợp đồng suy luận khác.
- `recognize_cue_regions` gọi `speech_first.transcribe` một lần cho danh sách vùng rời nhau. Callback trả kết quả riêng theo vùng, giữ thứ tự thời gian, tiến trình từng câu, checkpoint từng vùng. Callback không tích lũy toàn bộ hàng/word trong bộ nhớ.
- Không thêm model, tùy chọn hay thư viện.

## Đối chứng
- Kiểm thử mô phỏng 10 vùng: trước đây 11 lượt mở WAV (1 xác thực + 10 suy luận), hiện 2 (1 xác thực + 1 vòng suy luận). 10 lượt suy luận vẫn giữ nguyên nếu cache trống. Kết quả và thứ tự được kiểm tra bằng model giả lập.
- Hai yêu cầu trùng vùng qua API đơn và kiểm chứng câu: 1 lượt suy luận thay vì 2, theo kiểm thử model giả lập. Kiểm tra hai chiều và vô hiệu cache khi nguồn, model, beam, ngôn ngữ, glossary hoặc biên vùng thay đổi.
- API đơn không phải lệnh Nhận dạng tại điểm hiện tại trong GUI; tác vụ tại điểm có checkpoint riêng. Không công bố tăng tốc cho tác vụ đó.

## Nghiệm thu
- 90 kiểm thử chọn lọc đạt sau chỉnh sửa cuối, 2.62 giây, 1171 tệp Python phân tích cú pháp thành công.
- Hồi quy toàn bộ bị ngắt do giới hạn thực thi khoảng 12%, trước chỉnh sửa callback không tích lũy hàng. Không xác nhận hoàn tất.
- Chưa đo suy luận Whisper thực, GUI, DPI, RAM trên Windows; chưa chứng minh mức tăng tốc end-to-end, chưa hợp nhất toàn bộ pipeline phục hồi.
