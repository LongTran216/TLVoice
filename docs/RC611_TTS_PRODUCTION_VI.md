# RC611 – Unified raw audio admission

Tạo giọng một câu, lồng tiếng qua service và tạo giọng dài dùng chung quy tắc kiểm tra WAV và tín hiệu khi đọc/ghi cache raw: WAV hợp lệ, mẫu hữu hạn, peak >= -80 dBFS. Đọc truyện qua pipeline cũng áp dụng. Không phụ thuộc tùy chọn verify_signal khi đọc cache chung. Cache cũ đúng SHA nhưng không đạt quy tắc tín hiệu được thay thế bằng audio mới đã kiểm tra; không ghi đè mục hợp lệ. Truyền tiếp yêu cầu hủy. Không đổi định danh cache/checkpoint. Không đổi engine, tốc độ, timecode hoặc model. Không tự bật cache thử nghiệm: chưa có benchmark model thật. Kiểm tra tín hiệu không chứng minh nội dung đúng hoặc giọng tự nhiên. Chi phí quét tín hiệu cache hit có thể tăng. Không thay đổi quy tắc checkpoint riêng khi tắt verify_signal. Không nghiệm thu Windows GUI, INT8 hay toàn hệ thống.

Kiểm thử chọn lọc: 288 passed (xem reports/RC611_TESTS.txt); dùng fixture/PCM tổng hợp, không phải VieNeu thật.
