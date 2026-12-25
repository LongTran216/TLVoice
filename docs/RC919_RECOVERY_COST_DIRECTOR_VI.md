# RC919 – Intelligent Recovery Cost Director

Kế thừa RC918. Trong đối chứng PCM gốc tùy chọn ở chế độ deep, chỉ khi các vùng cạnh tranh ngân sách, giữ ưu tiên lịch sử/đối chứng RC917. Nếu không đổi thứ tự theo chứng cứ chiến lược, xét ứng viên cùng route âm học, còn vùng chưa phủ ít nhất bằng ứng viên đầu và thời lượng context không quá một nửa. Chọn tỷ lệ vùng mục tiêu / context lớn nhất trong số ứng viên đạt điều kiện. Kiểm tra ngân sách, hủy, vùng phủ hiện tại; không thay đổi ngưỡng chấp nhận, không bỏ ứng viên, không kết luận vùng thiếu là lời thoại thật. Không thêm model.

Báo cáo adaptive_raw_cost_reorders và adaptive_raw_cost_priority_ms: chênh lệch context được ưu tiên tại lần đổi thứ tự, không phải tổng thời gian tiết kiệm thực tế. Nếu mọi ứng viên đều được xử lý, tổng chi phí có thể không giảm.

Kiểm thử tích hợp ASR giả lập: cùng 3 lượt suy luận (2 chính, 1 đối chứng); context đối chứng 5.3 s -> 2.0 s, giảm 3.3 s (62.26%); vùng phủ đề xuất 200 ms -> 800 ms theo fixture. Không phải WER/CER, tốc độ ASR thực hoặc chứng cứ cải thiện trên dữ liệu thực. Kiểm thử hồi quy chọn lọc 533 đạt; chưa chạy toàn suite hay Windows/DPI, chưa benchmark model thực. ZIP mã nguồn, không chứa runtime/model đầy đủ.
