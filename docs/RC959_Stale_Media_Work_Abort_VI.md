# RC959 – Stale Media Work Abort

Kế thừa RC958. Dừng giải mã thumbnail tổng quan và chi tiết khi chữ ký nguồn thay đổi hoặc nguồn bị xóa; không tiếp tục giải mã các vị trí còn lại của yêu cầu lỗi thời. Kiểm tra chữ ký trước từng vị trí và trước khi trả kết quả. Waveform kiểm tra nguồn mỗi 16 khối PCM (8192 byte/khối) và trước khi trả kết quả; tiến trình được dọn qua finally hiện có. Tệp không có chữ ký ban đầu giữ hành vi cũ. Không thay đổi thuật toán chọn khung, chất lượng ảnh, hoặc ngân sách cache.

Kiểm thử: 81 passed in 9.08s, bao gồm 5 ca RC959 (4 ca thumbnail thay đổi/xóa và 1 ca FFmpeg waveform 90 giây). Thumbnail bị lỗi thời sau lượt thứ hai dừng ở 2 lượt, thay vì tiếp tục tới 8/32. Waveform dừng sau 16 khối tích lũy trong tình huống kiểm thử; đây không phải cam kết thời gian phản hồi vì tốc độ đọc phụ thuộc FFmpeg. Không đo tốc độ toàn ứng dụng. Không bổ sung dependency/model. Chưa nghiệm thu Qt/Windows/DPI, ASR thật hoặc giải mã nhiều timecode trong một tiến trình.
