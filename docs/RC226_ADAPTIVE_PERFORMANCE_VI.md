# RC226 – Adaptive Performance Engine (phạm vi triển khai)

- Quét thư viện định kỳ bằng worker đọc-only, một lượt duy nhất tại một thời điểm; GUI nhận kết quả bằng timer 250 ms chỉ khi có lượt quét. Bỏ snapshot cũ khi refresh hoặc thay thư mục; không áp dụng trong hộp thoại modal; đóng cửa sổ không chờ I/O. Không tự xóa file hoặc đăng ký giọng.
- Giữ đối chiếu SQLite và cập nhật widget trên GUI thread; quét thủ công và khởi tạo vẫn đồng bộ. Không tuyên bố GUI hoàn toàn không bị chặn. Worker daemon có thể còn chờ I/O nếu ổ mạng bị treo, nhưng không tạo thêm worker chồng lên.
- Báo cáo hiệu năng tách thời gian chờ quyền thực thi và thời gian trong thân tác vụ; tổng thời gian còn chứa chi phí chuẩn bị/hoàn tất. Dữ liệu cũ hiển thị dấu —. Không đo thời gian chờ hàng đợi trước khi vào scope.
- Giới hạn FFmpeg filter threads ở 1 khi trích PCM ASR, giữ nguyên format PCM, mẫu 16 kHz, thuật toán và cấu hình nhận dạng. Chưa đo ảnh hưởng tốc độ thực tế.
- Không thêm dependency, không thay engine, beam, model, hoặc chính sách cache/RAM hiện hữu. Điều phối CPU/RAM toàn hệ thống, cải tiến tái sử dụng model, đồng bộ TTS nâng cao và benchmark từng giai đoạn vẫn chưa hoàn tất.
- Nghiệm thu tiếp: Windows 11 Python 3.11, DPI 100/125/150/175/200%; thư viện lớn/ổ rời, mở modal, thay thư mục khi đang quét, đóng/mở; chạy VERIFY và benchmark cùng media/model/config RC225/226. Đo RTF, RSS, CER/WER và timecode trên media chuẩn. Không tuyên bố tăng tốc hay tăng chính xác khi thiếu số đo.
