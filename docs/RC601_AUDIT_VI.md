# RC601 – Adaptive Text Planning (ứng viên mã nguồn)
- Nâng cấp phân đoạn thích ứng: không giảm giới hạn chỉ vì mật độ dấu câu cao; giữ giới hạn 75% cho văn bản nhiều CJK. Ưu tiên đoạn văn/câu/cụm gần đầy, dùng khoảng trắng trước khi cắt cứng từ. Không tự sửa nội dung hay phát âm.
- Tạo giọng thông thường trên GUI và hai chức năng xem trước dùng cùng kế hoạch thích ứng. Tác vụ tài liệu/truyện dùng thuật toán mới khi bật adaptive. Lồng tiếng từng câu và API mặc định không thay đổi. Phiên bản policy mới tránh dùng sai checkpoint; có thể phải tạo lại đoạn khi nâng cấp.
- Đối chứng kế hoạch thích ứng 500 ký tự: chuỗi hội thoại ngắn 32→24 đoạn; văn bản lặp 29→22; trường hợp từ dài 2→3 để tránh cắt giữa từ; CJK 7→7. Đây là số đoạn đầu vào, không phải benchmark inference SDK.
- 207 kiểm thử chọn lọc đạt (10,80 giây). Chưa kiểm thử model thật, GUI Windows, toàn bộ hồi quy hoặc chất lượng nghe. Cache thử nghiệm RC598–600 giữ nguyên, chưa bật mặc định. Không thêm model/thư viện.

