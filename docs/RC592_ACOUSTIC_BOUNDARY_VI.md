# RC592 – Acoustic Boundary Intelligence (ứng viên mã nguồn)
- Dùng bản đồ lời nói đã xác thực theo nguồn và thời lượng, không thêm lượt VAD. Chỉ mở rộng biên của đề xuất timestamp hiện có khi cả hai biên nằm trong 250 ms của một vùng lời nói, mỗi đầu mở rộng tối thiểu 60 ms; không rút ngắn từ. Không lấn câu liền kề hoặc timestamp khác. Mọi đề xuất mở rộng cần nghe lại. Không áp dụng cho bản đồ nhạc.
- 132 test chọn lọc đạt, 2 bỏ qua; chưa nghiệm thu Windows/GUI hoặc âm thanh thật. Không thêm model. Chưa tích hợp CTC, chưa đưa tính toán ra khỏi GUI, chưa cải tổ các công cụ Biên tập khác.

Ví dụ tổng hợp: timestamp 400–1200 ms, VAD 300–1350 ms: đề xuất 300–1350 ms, cần nghe lại. Đây không phải xác minh nội dung hoặc benchmark trên âm thanh thật. VAD có thể chứa nhiễu hoặc lời nói không nhận dạng được. Không có bản đồ hợp lệ thì giữ nguyên RC591. Chỉ xét các câu đã có đề xuất, không tạo đề xuất mới cho câu chưa khớp.
