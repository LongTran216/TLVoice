# RC54 — Duyệt phân vai

## Quy trình trong giao diện

Mở **Nhận dạng & Dịch → Phân vai nhân vật → Duyệt vai và gán giọng**. Danh sách mặc định chỉ hiện nhãn trống, Chưa rõ hoặc Chưa xác định. Chọn dòng để xem bằng chứng trong tooltip, nghe tiếng gốc, rồi chọn hoặc nhập vai. Chọn giọng TTS áp dụng cho các câu cùng vai. Đánh dấu **Khóa nhãn câu sau khi lưu** để lưu xác nhận theo cue. Mở bộ lọc để xem cả câu đã rõ.

Kết quả duyệt chỉ được lưu khi nguồn, bảng phụ đề, bindings và dữ liệu casting còn nguyên. Một lượt phân tích trả về sau đó kiểm tra danh sách khóa trước khi ghi nhãn. Khi đổi nguồn hoặc sửa dữ liệu trong lúc cửa sổ mở, thay đổi duyệt bị từ chối.

## Kiểm tra

- 1.009 pytest đạt trên Linux, Python 3.12, PySide6 6.8.3, FFmpeg 7.1.5.
- Tích hợp Qt kiểm tra nghe theo đoạn, lọc câu chưa rõ, tên vai, bindings giọng, khóa dòng và bỏ qua nhãn đã khóa trong kết quả phân tích giả lập. Kiểm tra lại việc thay nguồn giữa lúc cửa sổ mở.
- Bốn lượt bố cục Qt đạt 147/147 kiểm tra ở DPI 100%, 125%, 150% và 200% trên màn hình ảo 4K.
- Tập mẫu `tests/media/rc54/overlap.mp4` có hai tiếng chồng nhau, nhạc nền nhẹ, hai cách đọc tổng cộng ba câu và khoảng im lặng dài. JSON kèm nhãn tham chiếu cho người nói và nhóm giọng.

Công cụ chấm tính DER có tính vùng chồng lấn và không tối ưu hoán vị tên người nói. Nhãn nhóm giọng được chấm riêng, gồm số đúng, sai và chưa xác định. Đây là số liệu trên bộ mẫu dựng, không đại diện độ chính xác trên phim thực tế. Sherpa-ONNX và model phân loại thật chưa được cài trong môi trường này. Cần chạy benchmark với nhãn tham chiếu của người dùng và nghiệm thu phát âm thanh trên Windows 11 CPU-only.
