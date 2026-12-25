# RC977 – Kiểm chứng độc lập chứng cứ gộp người nói

Nền RC976. Phiên bản 18.0.165rc977.

Trong bước refine, khoảng mẫu không chồng lấn vẫn có thể chứa PCM giống hệt nhau (đoạn lặp trong video). RC977 tính SHA-256 của mẫu PCM hợp lệ trước khi trích xuất. Bản sao trong cùng nhóm chỉ tính một lần; PCM xuất hiện trong nhiều nhóm ứng viên bị loại khỏi mọi nhóm liên quan. Chỉ nhóm còn ít nhất hai mẫu độc lập được trích xuất. Không thay đổi ngưỡng cosine 0,88, complete-link, kiểm tra chồng lấn, model đối chứng, timecode hoặc chế độ thử nghiệm tự tách nhóm.

Kiểm thử giả lập: hai nhóm mỗi nhóm hai mẫu, một mẫu trùng giữa nhóm: 0 lượt gọi extractor thay vì 4, không gộp. Hai mẫu trùng trong một nhóm: chỉ hai lượt ở nhóm còn lại, không gộp. Bốn mẫu PCM khác nhau với embedding đồng nhất: vẫn gộp. Ba mẫu trong một nhóm có một bản sao, còn hai mẫu độc lập: vẫn gộp nếu các điều kiện khác đạt.

Kiểm thử cũ dùng PCM hằng giống nhau được đổi thành các vùng PCM tổng hợp khác nhau để tiếp tục kiểm chứng mục đích ban đầu; kiểm thử cache trực tiếp với cùng PCM vẫn giữ nguyên. 50 bài trực tiếp đạt; 540 bài hồi quy chọn lọc đạt, 2 bỏ qua (nhóm trực tiếp trùng hồi quy). Xem reports/rc977*.log.

Giới hạn: SHA-256 thêm chi phí quét PCM; chỉ nhận dạng bản sao chính xác theo byte, không nhận dạng bản sao đã biến đổi. Chính sách bảo thủ có thể bỏ qua gộp đúng. Chưa đo DER, ONNX thực tế, CPU/RAM, Windows 11, DPI, toàn bộ suite hay fusion hình ảnh. Không thêm model hoặc thư viện. Gói mã nguồn, không gồm runtime/model offline.
