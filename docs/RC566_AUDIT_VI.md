# RC566 – Intelligent Dubbing Optimization
- Kiểm tra PCM16 trực tiếp bằng min/max số nguyên, giữ nguyên ngưỡng biên độ và số mẫu; mở rộng số nguyên trước khi đổi dấu để xử lý -32768. Các định dạng khác giữ kiểm tra float và NaN/Inf.
- Với checkpoint và tempo gần 1, câu vừa khung trả về nguồn ngay, không mở lại header. Trường hợp tràn dù là đuôi zero nhỏ giữ nguyên đường xử lý cũ.
- Không thay đổi model, giọng, cấu hình căn thời gian, khóa cache hoặc chính sách chồng giọng. Không thêm tùy chọn GUI.
- Model đã có cơ chế tái sử dụng SDK và checkpoint; không thay đổi vòng đời model khi chưa có benchmark suy luận thật.
- Kiểm thử 130 bài liên quan đạt. Hồi quy toàn bộ chưa hoàn tất vì timeout. Không nghiệm thu Windows GUI, DPI, RAM hoặc VieNeu thực tế.
