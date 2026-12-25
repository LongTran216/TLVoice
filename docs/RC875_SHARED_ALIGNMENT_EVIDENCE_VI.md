# RC875 – Shared Alignment Search Evidence

Nguồn: RC874. Hai đường phục hồi chọn lọc và kiểm chứng ngữ cảnh chuyển biên ASR cùng nội dung sang CTC Precise. Biên này chỉ là gợi ý tìm kiếm, không phải timecode được xác nhận. Ghép duy nhất theo văn bản chuẩn hóa và timecode gốc; bỏ qua karaoke, nội dung đã đổi và bản ghi mơ hồ. Ngữ cảnh tính theo biên hiện hành, thêm 80 ms, tối thiểu 500 ms, tối đa trái 1500 ms / phải 1200 ms. Không giảm biên đã được cấp bởi phân tích âm học. Giới hạn ngân sách, giới hạn câu liền kề và CTC 12 giây giữ nguyên.

Bài thử mô phỏng: cue 2–3 giây, gợi ý bắt đầu 1,1 giây. Cửa sổ cũ 1,5–3,5 giây không chứa điểm bắt đầu; cửa sổ mới 1,02–3,5 giây chứa điểm đó. Aligner giả lập sửa đầu câu 900 ms; PCM tăng từ 32000 lên 39680 mẫu. Không chứng minh chất lượng model thật.

281 kiểm thử đã chọn đạt (7 mới), Linux. Chưa nghiệm thu Windows, model thật, đa ngôn ngữ, kho bằng chứng toàn cục hoặc Preview. Không thêm phụ thuộc. Ngữ cảnh lớn có thể tăng chi phí hoặc khiến ngân sách từ chối ứng viên; không tăng ngân sách tổng. Không tự sửa khi CTC thiếu bằng chứng.
