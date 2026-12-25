# RC858 — Recovery Evidence Consolidation

Kế thừa RC857. Hai đường xử lý được sửa: recover_gaps kiểm tra bằng chứng từ và điểm tin cậy ở cả hai lượt, từ chối từ ngoài biên đoạn hoặc PCM, không chạy lượt hai nếu lượt đầu không hợp lệ. Vẫn hỗ trợ đoạn không có từ hoặc từ không có probability trong đường legacy này. retry_segments không chấp nhận danh sách từ bị cắt một phần, giữ nguyên câu cũ nếu ứng viên có từ vượt biên đoạn/cửa sổ. Không đổi model, ngân sách hoặc giao diện.

14 kiểm thử mới; 242 kiểm thử chọn lọc đạt. Xem reports/test_results/RC858_SELECTED.txt. Kiểm thử dùng ASR mô phỏng, không xác nhận chất lượng âm học thực tế. Ngưỡng biên nghiêm ngặt có thể từ chối từ hợp lệ vượt biên đoạn; chưa có hiệu chỉnh bằng corpus thực. Chưa hoàn thiện Forced Alignment đa ngôn ngữ, GUI Windows hoặc hợp nhất toàn bộ engine. ZIP mã nguồn, không chứa runtime/model portable.
