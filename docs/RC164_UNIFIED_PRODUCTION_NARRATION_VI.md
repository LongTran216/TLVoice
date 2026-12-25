# RC164 – Unified Production Studio / Semantic Narration

## Sách & Tài liệu
- Chia đoạn theo ngữ nghĩa (mặc định bật trong giao diện tài liệu): ưu tiên đoạn văn, câu, cụm từ, khoảng trắng, sau cùng mới cắt theo giới hạn ký tự. Chuẩn Unicode NFC. Không tự sửa câu hoặc lược ý. Đây là heuristic, không phải phân tích ngữ nghĩa bằng AI; vẫn có thể ngắt từ rất dài.
- Đọc đơn vị đo tiếng Việt (mặc định tắt): chỉ chuyển một số ký hiệu sau số nguyên (km, cm, mm, kg, °C) thành cách viết đọc. Không chuẩn hóa toàn diện số, ngày tháng, tên riêng; tắt nếu tài liệu không phải tiếng Việt. Kiểm tra trước với tài liệu chuyên ngành.
- Phạm vi chương: để trống = tất cả; `1,3-5` = mục 1,3,4,5 theo thứ tự mục lục đã phân tích (kể cả mở đầu). Phạm vi vượt số mục thật bị từ chối trước khi tổng hợp giọng. PDF scan có thể đổi mục lục sau OCR. Phạm vi được xóa khi mở file mới.
- Bản xuất phạm vi có thư mục riêng, giữ số chương gốc; các phạm vi cùng nguồn và cấu hình có thể dùng chung checkpoint WAV từng đoạn, được bảo vệ bằng khóa theo nguồn/cấu hình. Không ghi đè bản toàn bộ sách. Không tái sử dụng checkpoint sai chính sách chia đoạn. Nếu tiếp tục job RC163, bỏ tick ngữ nghĩa và đọc đơn vị, giữ các cài đặt cũ và phạm vi trống.
- Tiến trình tính trên các chương được chọn. Chế độ worker audiobook RC162, bảo vệ RAM RC161 và OCR PDF RC162 tiếp tục hoạt động qua tham số worker hiện có. Bản frozen chưa hỗ trợ worker này.

## Phạm vi và tồn đọng
Không có dependency mới. Không thay đổi model, thuật toán nhận dạng hay Preview/Proxy RC163. Chưa có UI sửa từng đoạn và tái tạo chỉ đoạn sửa, dự án sách độc lập, phân tích bố cục PDF đa cột, chuẩn hóa phát âm tổng quát, adaptive chunk theo RAM thực tế, kiểm chứng chất lượng bằng model thật, cải tiến phục hồi hình ảnh hoặc worker độc lập toàn hệ thống. Duy trì trong lộ trình RC165/D4–D6. Chưa benchmark GUI Windows, Portable, VieNeu thật; chọn lọc test trên Linux.
