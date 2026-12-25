# RC171 – Speaker & Acoustic Intelligence

Nền tảng RC170. Không thêm dependency, không đưa pyannote vào đường xử lý mới, không đổi tùy chọn một giọng/phân vai.

## Thay đổi
- Sherpa auto clustering: đối chứng embedding thứ hai chỉ với các nhóm có ít nhất một cặp đủ điều kiện theo model chính (complete-link >= 0,88, không có khoảng người nói xung đột). Không loại cặp chỉ vì không được chọn trong lần gộp tham lam đầu tiên. Model đối chứng chỉ được nạp khi có yêu cầu suy luận. Nếu đã cấu hình model phụ, không bỏ điều kiện đồng thuận của model phụ.
- Xung đột khoảng thời gian: quét theo mốc bắt đầu, giữ thời điểm kết thúc lớn nhất theo người nói; không tạo lát cắt danh sách các lượt thoại cho từng lượt. Các mốc chạm nhau không được xem là chồng lấn. Đây là kiểm tra annotation, không phải phát hiện chồng lời trực tiếp từ âm thanh.
- Hồ sơ nhóm giọng: tối thiểu 3 mẫu độc lập, tổng thời lượng lời nói VAD >= 3000 ms (trước đây tính độ dài khung phụ đề), không lấy mẫu có timecode VAD ngoài khung hoặc thời lượng lời nói bất khả thi. Giữ nguyên quy tắc từ chối bằng chứng mạnh mâu thuẫn và nhãn chưa xác định. Nhãn nam/nữ là ước lượng chất giọng, không phải xác định giới tính cá nhân.
- Phiên bản cache Sherpa tự đổi theo __version__; không dùng nhầm kết quả phân vai của RC170.

## Sử dụng
Chọn Sherpa ONNX như trước. Đối chứng chọn lọc áp dụng khi tự động xác định số người nói và có model embedding_verify.onnx cục bộ tương thích. Khi chỉ có model chính, đường gộp cũ vẫn được giữ. Không tự tải model phụ. Kiểm tra các câu Chưa rõ / Chưa xác định bằng công cụ hiện có; giữ gán thủ công. Dấu tick sử dụng giọng phân vai ở lồng tiếng vẫn độc lập.

## Nghiệm thu
Cần so sánh cùng nguồn, model, số người nói, cấu hình CPU và nhãn chuẩn. Đo DER bằng speaker_acceptance.diarization_error với ánh xạ nhãn chung đã xác minh; hàm hiện tại không tự tìm hoán vị nhãn. Đo số lượt embedding, thời gian và RSS cây tiến trình; kiểm tra đặc biệt hội thoại ngắn, nhiều người, giọng gần giống, nhiễu và chồng lời. Chưa có model thật để xác nhận DER, RAM hoặc tốc độ.

## Tồn đọng
Không thay ngưỡng clustering chính hoặc huấn luyện classifier; chưa có embedding cache xuyên tác vụ, phát hiện overlap âm học mới, đánh giá model thật, GUI Windows hoặc Portable. Giữ Batch ASR, Foreground OCR và cache xuyên tài liệu ở tùy chọn hiện có, chưa đủ bằng chứng bật mặc định. Giữ tồn đọng RC170 và kế hoạch RC172 Precision Timing & Natural Dubbing.
