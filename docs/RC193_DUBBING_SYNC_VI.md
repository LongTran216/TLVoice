# RC193 – Natural Dubbing & Precision Synchronization

## Thay đổi
- Tính đỉnh PCM ngay khi ghi từng khối audio không chồng lời, thay vì quét lại toàn bộ track. Giữ nguyên phép tính gain, không thay đổi mẫu PCM, timecode, thuật toán TTS hoặc ngưỡng tốc độ.
- Chế độ tắt căn khớp có thể trộn lời: giữ quét đỉnh sau khi trộn để xử lý đúng giao thoa.
- Kiểm tra phần vượt khung trên WAV đang mở, khôi phục vị trí đọc kể cả khi có phần đuôi số 0. Không bỏ kiểm tra phần đuôi có tiếng.
- Với track 10 phút 24 kHz float32, loại bỏ một lượt quét 57,600,000 byte của track ở chế độ không chồng lời; không đồng nghĩa giảm RAM đỉnh tương ứng.

## Kiểm thử
109 kiểm thử hồi quy chọn lọc đạt, gồm 4 trường hợp mới: đuôi zero/có tiếng, PCM không chồng lời và trộn lời. Kiểm thử dùng WAV checkpoint thực, không dùng model VieNeu thật.

## Tồn đọng
Dự đoán thời lượng trước TTS, giảm tạo lại câu, giới hạn tốc độ kết hợp và đánh giá tự nhiên vẫn chưa hoàn thiện. Giữ nguyên chính sách hiện tại để tránh thay đổi chất lượng chưa được nghiệm thu. Chưa chạy full suite, chưa benchmark Windows/model thật, chưa đo tăng tốc end-to-end. Các tồn đọng RC188–192 (tự phục hồi worker, điều phối xuyên tiến trình, Portable EXE, ASR/OCR thử nghiệm, Sherpa DER, VFR, nền phức tạp) vẫn mở. RC194 tiếp theo: audiobook và tài liệu.
