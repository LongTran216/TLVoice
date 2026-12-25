# RC660 – Intelligent Boundary Recovery

## Thay đổi thực tế
- Chế độ Chuyên sâu: đối chứng PCM gốc không chỉ cho vùng không có đề xuất, mà còn cho phần dư từ 200 ms sau khi chiếu và chấp nhận kết quả tăng cường. Các phần dư ngắn hơn vẫn được báo cáo nếu đạt ngưỡng 100 ms hiện có, không được xác nhận là khoảng lặng.
- Kiểm tra lại phần dư trước khi đọc PCM/gọi ASR; không chiếm ngân sách cho vùng đã được lấp. Giữ nguyên cửa sổ ngữ cảnh thực tế, cache PCM gốc và bộ chiếu từ hiện có; không ghi đè câu đã phục hồi. Phần từ cắt biên chỉ được trích khi timestamp đầy đủ, khớp văn bản và xác suất từ >= 0,60 theo bộ kiểm tra hiện có.
- Giữ nguyên giới hạn 4 lượt đối chứng mới / 30 giây trong ngân sách Chuyên sâu, giữ nguyên chế độ Nhanh/Cân bằng. Báo cáo thêm số phần dư được xét và số vùng đã lấp trước suy luận. Không thêm model.
- Ngưỡng 200 ms là heuristic thiết kế chưa hiệu chỉnh trên video thật. Có thể tăng số lượt ASR so với RC659 khi có phần dư và đủ ngân sách. Không tuyên bố tăng tốc hoặc tăng WER/CER thực tế.

## Nghiệm thu
145 kiểm thử chọn lọc đạt, gồm 5 kiểm thử mới: phục hồi một phần, giữ câu chính, tái sử dụng cache không tốn ngân sách, không đối chứng phần dư ngắn, giới hạn ngân sách và trích từ sát biên có xác suất phù hợp. Xem reports/rc660_regression.log.

## Giới hạn
Chưa nghiệm thu model/video thực, GUI Windows/DPI hoặc toàn bộ suite. Chưa giải quyết phân biệt lệch timecode và thiếu từ bằng bằng chứng độc lập, tái sử dụng toàn bộ timestamp giữa các tác vụ, đa engine, đồng bộ cache đa tiến trình. Bản ZIP mã nguồn không kèm model hay runtime.
