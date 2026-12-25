# RC227 – Precision Intelligence

## Đã triển khai
- Chỉ hoãn kiểm chứng câu điểm cao khi có đủ nội dung từ khớp câu (chuẩn hóa chữ/số), xác suất từng từ hợp lệ, timecode từng từ hữu hạn và có thứ tự. Kiểm tra mỗi câu một lần thay vì hai lần. Hủy tác vụ được kiểm tra trong vòng phân loại.
- Với cả tuyến retry cũ và tuyến recovery chọn lọc, không tự thay nội dung khác biệt chỉ dựa vào điểm logprob tăng. Tuyến chọn lọc ghi ứng viên khác biệt vào uncertain_existing. Có thể chấp nhận cập nhật khi nội dung chuẩn hóa khớp; dấu câu/hoa thường có thể khác. Tuyến cũ không có báo cáo ứng viên riêng.
- Dùng hợp các khoảng thời gian gốc và bisect để kiểm tra giao nhau với đoạn phục hồi; chỉ dò tuyến tính phần bổ sung bị giới hạn bởi ngân sách suy luận. Bảo vệ cả vùng gốc trước khi retry rút ngắn câu. Tránh so sánh hai mảng PCM hai lần.
- Kiểm tra PCM bằng 0 theo từng khối 1 giây, giữ vị trí đọc; không bỏ vùng có mẫu khác 0. Kiểm tra số byte đọc trong đối chứng và retry cũ, không suy luận với đoạn đọc thiếu.
- Đổi tên checkpoint kết quả retry thành retry-rc227 để không dùng lại kết quả thay văn bản theo chính sách cũ; giữ checkpoint primary và cache bằng chứng thô. Kết quả retry/gap phụ thuộc upstream vẫn được kiểm tra.
- Không đổi model, beam, dependency hay ngân sách suy luận. Chính sách thận trọng có thể giữ lại lỗi nhận dạng ban đầu hoặc tăng lượt đối chứng ở câu thiếu bằng chứng từ. Không coi điểm tin cậy hay VAD là xác nhận đầy đủ lời nói.

## Kiểm thử
94 bài chọn lọc đạt trên Linux Python 3.13.5; bao gồm test mới cho bảo vệ câu, word evidence, PCM và hồi quy RC225/226, cache, tài nguyên, speaker. Các fixture cũ được cập nhật để cung cấp timecode/từ thật và tên checkpoint mới. Xem reports/rc227_selected_tests.txt.

## Tồn đọng
Chưa benchmark model thật (RTF, CER/WER, độ lệch timecode, peak RAM), chưa kiểm thử toàn bộ bộ test, Windows GUI/DPI, portable; chưa hoàn thiện điều phối CPU/RAM toàn hệ thống, tái sử dụng model và chuyển quét thủ công/đối chiếu thư viện khỏi GUI từ RC226. Chưa triển khai bộ điều khiển TTS nâng cao RC228. Không tuyên bố phần trăm tăng tốc hoặc cải thiện độ chính xác thực tế. So sánh RC226/227 trên cùng media/model/config và xác nhận số câu mất/thừa, timecode trước khi phát hành production.
