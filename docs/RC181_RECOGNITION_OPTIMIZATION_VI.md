# RC181 – Intelligent Recognition Optimization

Nâng cấp trực tiếp RC180, không thêm dependency, không thay đổi mặc định engine hay ngưỡng kiểm chứng.

## Thay đổi
- `interval_index.py`: chỉ mục khoảng nửa mở, giữ thứ tự chỉ số gốc; hỗ trợ khoảng lồng, trùng, không sắp xếp. `subtitle_recovery.plan` xây dựng một chỉ mục OCR và một chỉ mục ASR thay vì quét toàn bộ danh sách cho mỗi ứng viên. Giữ nguyên chính sách vùng an toàn, ngân sách và điều kiện chồng lấn.
- `omission_recovery.py`: chuẩn hóa văn bản một lần và tra khoảng liên quan; bảo toàn kiểm tra các khoảng không hợp lệ theo hành vi cũ. Đọc PCM và chuyển Float32 chỉ khi cache CTC thiếu; không đổi nội dung hoặc timecode khi thiếu bằng chứng.
- `recall_verifier.py`: xin ngân sách Sherpa trước khi đọc PCM trên cache miss, không đọc khi ngân sách đã hết; cache hit vẫn không mất lượt suy luận.
- Đồng bộ phiên bản và tên Portable RC181.

## Kiểm thử và giới hạn
165 test chọn lọc đạt (10,64s), gồm 5 test mới. Lần chạy hồi quy mở rộng bị timeout sau 64%, không có marker thất bại trong log thu được. Benchmark lập kế hoạch với 1800 dòng OCR và 900 dòng ASR, dữ liệu tổng hợp, 3 lượt mỗi phiên bản: trung vị RC180 689,28 ms; RC181 17,15 ms; kế hoạch và audit giống nhau. Đây không phải benchmark toàn tác vụ hoặc model thật. Chỉ mục có thể vẫn phải duyệt nhiều khoảng ở dữ liệu lồng/chồng lấn dày đặc, sử dụng bộ nhớ bổ sung O(n).

Chưa nghiệm thu Whisper, Sherpa, CTC, OCR, GUI Windows 11 hoặc Portable thực tế. Không thay đổi Batch ASR hay Foreground OCR. Các khóa checkpoint chứa phiên bản có thể đổi khi nâng cấp. Giữ lại tồn đọng của RC180.

## Hướng kiểm tra trên Windows
`VERIFY_PRODUCTION.bat --output reports\acceptance-rc181 --tests`

Dùng cùng video, cùng engine, cùng model và thiết lập để chạy RC180/RC181; tách lượt cache nguội và cache nóng; so sánh CER/WER, timecode và thời gian từng bước. Không bật thuật toán thử nghiệm mặc định nếu chưa đạt nghiệm thu.
