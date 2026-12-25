# RC161 – Precision Dubbing & TTS Memory Protection

## Sự cố báo cáo
Ảnh của người dùng: sách/tài liệu đang đọc chương 1, đoạn 13/91; RAM khả dụng 0,6/15,8 GiB, RSS VNVoice 6,43 GiB, ngân sách CPU một luồng. RSS không phải phép đo riêng của model, không thể kết luận rò RAM từ một ảnh. RC160 giữ VieNeu ONNX qua các đoạn và ngưỡng bảo vệ chung chỉ 512 MiB; giảm luồng không giải phóng model đã nạp.

## Thay đổi
- Kiểm tra RAM dưới khóa model trước nạp và trước suy luận TTS, kể cả sau lần nạp đầu tiên. Ngưỡng chính sách 2 GiB khi chưa nạp, 768 MiB khi đã nạp. Đây là khoảng dự phòng, không phải dự đoán nhu cầu thực của model.
- Nếu thiếu RAM, thử GC và đo lại. Nếu vẫn thiếu, bỏ tham chiếu model đã nạp, GC rồi tạm dừng; không tự tải lại liên tục. Không kết thúc tiến trình khác, không ép giảm chất lượng. Không đảm bảo allocator native trả RAM ngay.
- Pipeline dài giữ các WAV hoàn thành và manifest paused; chạy lại cùng nguồn/giọng/kích thước đoạn/tốc độ để tiếp tục. Dữ liệu đích cũ được bảo toàn. Lồng tiếng chỉ có thể tái sử dụng WAV nếu checkpoint đã bật.
- Trước ghép audio dài, tái sử dụng chính sách thu hồi TTS nhàn rỗi hiện có (Eco hoặc RAM dưới 4 GiB). Không unload khi đang suy luận.
- Bật cache kiểm chứng transcript theo checkpoint của pipeline dài; không thay chính sách kiểm chứng.
- Lồng tiếng adaptive thử tái phân bổ thời gian trước khi chọn câu cần tái tổng hợp theo cụm. Giữ ngưỡng lựa chọn 1,60x, giới hạn tốc độ và kiểm tra audio đầu ra cũ.
- UI nhận trạng thái tạm dừng vì RAM (không hiện hộp thoại lỗi đỏ theo đường hủy thông thường).

## Cách sử dụng
Đóng tác vụ khác đang dùng nhiều RAM. Chạy lại tác vụ audiobook từ cùng tài liệu, cùng thư mục và thông số để resume; không xóa projects hoặc checkpoint. Kiểm tra Task Manager: RAM khả dụng, RSS/working set và commit. Theo dõi peak RSS theo báo cáo quality_reports. Nếu thường xuyên tạm dừng ngay sau nạp, cần giải phóng thêm RAM hoặc khởi động lại VNVoice; không tăng giới hạn chỉ để ép chạy.

## Giới hạn
Chưa đo VieNeu thật trên Windows. Chưa cô lập TTS bằng subprocess, chưa xác minh RAM native giảm hoặc leak, chưa thay đổi thread pool ONNX SDK, chưa xây dự đoán thời lượng theo giọng hay thuật toán prosody mới. Chưa chạy toàn bộ suite. Cơ chế dừng ở ranh giới suy luận, không ngắt inference native đang chạy. Tác vụ GUI ghi tạm dừng RAM theo đường cancelled; manifest long TTS ghi paused. Không tự chạy lại sau khi tạm dừng. Các trường hợp đoạn cache đã có không cần nạp TTS.
