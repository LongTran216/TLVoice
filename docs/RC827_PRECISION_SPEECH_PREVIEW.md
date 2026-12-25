# RC827 – Precision Speech Timing & Unified Preview

## Phạm vi triển khai
- Whisper ở chế độ Đồng bộ lời thoại Cân bằng/Chính xác: kiểm chứng đầu câu bằng PCM gốc. Chỉ dời biên qua tiền tố PCM bằng 0 tuyệt đối (60–550 ms), có tín hiệu tiếp theo đủ mạnh trong 60 ms. Không cắt âm tiết nhỏ khác 0. Chế độ Nhanh không đổi.
- Kiểm chứng biên cuối: nếu có bản đồ VAD đã tính, chỉ ước lượng phần đuôi 40–160 ms trong một vùng VAD phù hợp, PCM liên tục và không xâm phạm câu bên cạnh. Vùng dài hoặc mơ hồ được giữ trong báo cáo, không tự kéo dài. CTC tiếng Trung chọn lọc vẫn theo chính sách hiện có nếu có model tương thích. Độ bao phủ VAD không chứng minh nội dung từng từ đầy đủ.
- Ngăn sử dụng biên từ chồng lấn trong bước tách/định thời gian của ASR chính. Không đổi Beam, model, hoặc ngân sách suy luận.
- Bố cục khung hình: áp dụng đồng thời khung xuất/cách đặt hình, gọi làm mới Preview cả khi giá trị combo không đổi. Nếu sửa vị trí câu đã chọn ngoài thời điểm hiện tại, yêu cầu tua đến giữa câu. Giữ quy ước X/Y chuẩn 1920×1080. Dùng quy tắc tỷ lệ chữ và ngắt dòng tương ứng live preview, vẽ khung chọn sát nội dung hơn. Lưu khung, fit và cỡ chữ trong snapshot; phục hồi dự án cũ tương thích.
- Nền mờ Preview dùng frame đã giải mã từ cùng QVideoSink, thu nhỏ 12×20 và phóng mượt, tối đa khoảng 8,3 lượt cập nhật/giây. Đây là mô phỏng nền mờ, không phải kernel FFmpeg. Chi phí chuyển frame thực tế chưa đo trên Windows. Bố cục không bảo đảm hiệu ứng chữ/kerning giống libass từng pixel. Chế độ ghép video/audio cũng sử dụng backdrop và bật Preview khung xuất khi áp dụng bố cục.
- Xuất video: QToolButton ẩn/hiện giống Âm thanh, ghi nhớ trạng thái; mặc định thu gọn. Khung hình/Bố cục và Đầu ra/Tự động hóa đặt hai cột khi đủ rộng, tự xếp dọc khi thiếu không gian. Giữ ba nút xử lý chính.

## Kiểm thử
156 kiểm thử được chọn đã đạt (xem RC827_SELECTED.txt). Bao gồm 12 kiểm thử mới dùng PCM tổng hợp, test snapshot, phân tích AST/wiring GUI và tỷ lệ hình học. Đợt hồi quy rộng hơn chưa hoàn tất do giới hạn thực thi; không xem là đạt. Không có PySide6 trong môi trường Linux/Python 3.13.5 này; chưa nghiệm thu GUI thật, Windows 11, DPI, Qt multimedia, Faster-Whisper thực tế hoặc benchmark chất lượng lời thoại. Tệp này là mã nguồn, không chứa runtime/model portable.

## Tự kiểm tra trên máy đích
1. Mở video mẫu có lời thoại gốc và chạy Nhận dạng lời thoại ở chế độ Thông minh + Chính xác. So sánh mốc bắt đầu/kết thúc với waveform và nghe tại các câu nghi thiếu. Xem báo cáo ASR; không xem biên VAD là xác nhận từ.
2. Chọn video 9:16 và nền mờ; mở Xem bố cục khung hình, chỉnh vị trí/cỡ chữ rồi Áp dụng. Kiểm tra ngay Preview trực tiếp đang tạm dừng, phát tiếp và thử Xem khung xuất 20s. Thử đổi về khung nguồn.
3. Thu gọn/mở Xuất video, thay đổi kích thước cửa sổ, kiểm tra 100%, 125%, 150% và 200% DPI. Lưu/khôi phục phiên để kiểm tra khung hình/cỡ chữ.
4. Lặp lại kiểm tra Preview khung xuất tại tab Ghép video & audio.
5. Nếu còn lệch timecode, cung cấp clip ngắn nguồn và SRT kết quả để đo lỗi biên đầu/cuối và tỷ lệ sót từ. Không tự kéo giãn lời thoại hoặc sửa đồng loạt theo độ lệch chưa đo.
