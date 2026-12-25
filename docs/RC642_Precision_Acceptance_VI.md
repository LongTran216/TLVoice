# RC642 – Precision Acceptance Diagnostics

Cải tiến công cụ nghiệm thu FP32/INT8: từ chối cặp đo trùng, luồng không hợp lệ, lượt nạp model hoặc RTF không nhất quán; tính tỷ lệ RTF từ dữ liệu từng lượt thay vì tin giá trị tổng hợp. Báo cáo thêm tỷ lệ thời lượng, chênh lệch RMS, khoảng lặng, clipping và cờ RMS bằng 0 cho từng cặp có đủ dữ liệu. Xác thực metadata mẫu giọng sau mỗi tiến trình đo. Không tự động phê duyệt chất lượng hay bật INT8/cache. Kiểm thử chọn lọc 300 đạt, 9 trường hợp mới. Chưa chạy model thật, chưa kiểm tra Windows 11 hoặc toàn bộ hệ thống. Các chỉ số tín hiệu không chứng minh chất lượng phát âm; cần nghe đối chứng và ASR thực tế. Đây là ZIP mã nguồn, không kèm model.

Lệnh trên Windows (thư mục VNVoice, model đã cài):

`BENCHMARK_TTS_PRECISION.bat --output D:\tts_rc642_test --threads 4 --repeats 3 --verify-asr`

Thư mục đầu ra phải chưa tồn tại. INT8 yêu cầu VNNI được xác nhận và VieNeu 3.8.5. Xem comparison.json và nghe WAV cặp FP32/INT8. Không thay đổi cấu hình sản xuất.
