# RC185 – Speaker & Dubbing Completion

Nền: RC184. Không thêm dependency. Không đổi mặc định thuật toán thử nghiệm.

- Sherpa refinement: dùng lại danh sách vùng mẫu đã tính khi kiểm tra điều kiện nạp extractor. Không thay đổi ngưỡng gộp hoặc kết quả lựa chọn mẫu.
- Pitch casting: loại bỏ khoảng xung đột khác người nói như trước, sau đó hợp nhất khoảng trùng/lồng của cùng người nói. Không tính lặp bằng chứng hoặc tiêu ngân sách 18 giây nhiều lần cho cùng vùng. Kiểm tra nguồn trước/sau và hủy trước trả kết quả. Đây là phương pháp ước lượng đặc điểm âm học, không xác định giới tính cá nhân.
- Speaker result cache: từ chối WAV thay đổi trong quá trình hash. Không thay đổi chính sách model hoặc mở rộng cache embedding xuyên tác vụ.
- Dubbing: dùng số frame đã xác minh thay vì đọc header thêm một lần sau chuẩn hóa; dùng chung số frame trong báo cáo fit. Hiển thị tốc độ lọc kết hợp và cảnh báo >1.30x (ngưỡng gợi ý, không phải điểm chất lượng). Không đổi giới hạn fit 3x adaptive hay chính sách một giọng/phân vai.
- Đồng bộ tên Portable RC185.

## Tồn đọng
Model thật: DER Sherpa, độ chính xác classifier, Batch ASR, Foreground OCR, Hybrid, chất lượng TTS và cache xuyên tài liệu chưa nghiệm thu. Cache embedding xuyên tác vụ, tối ưu tốc độ VieNeu, khử trùng lặp WAV, xử lý lỗi OCR gián đoạn, VFR proxy, nền phục hồi phức tạp, worker isolation toàn diện chưa hoàn thành. Adaptive chunk vẫn thử nghiệm. GUI/Portable Windows chưa nghiệm thu. Không đánh dấu hoàn thành các hạng mục trên.

## Cách kiểm tra
Chạy VERIFY_PRODUCTION.bat --output reports\acceptance-rc185 --tests trên Windows. Dùng thêm --models --speech đường dẫn WAV lời thoại thực để nghiệm thu model. Cần đánh giá mẫu lời thoại nhiều người có chồng lấn và nghe các câu tốc độ kết hợp cao; không dùng cảnh báo tốc độ để kết luận lỗi giọng.
