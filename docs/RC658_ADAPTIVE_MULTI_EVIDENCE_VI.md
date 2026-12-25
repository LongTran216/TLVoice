# RC658 – Adaptive Multi-Evidence Recovery

- Dùng lại cache ngữ cảnh vùng đơn khi kế hoạch gộp nhóm thay đổi, chỉ khi chiếu bằng chứng hợp lệ vào vùng đích không còn khoảng thiếu từ 100 ms trở lên. Không coi đây là xác nhận đúng nội dung.
- Nếu vùng đơn rỗng hoặc chỉ được bao phủ một phần, giữ cơ hội nhận dạng ngữ cảnh mới. Nếu việc rút gọn nhóm sẽ quay lại cache chưa đủ, giữ ngữ cảnh rộng và chỉ chiếu vào vùng chưa xử lý.
- Thống kê số vùng và thời lượng đích dùng lại trong báo cáo duyệt. Không đổi ngân sách, không thêm model/phụ thuộc. Giữ giao diện RC656 và bước duyệt.
- 194 kiểm thử chọn lọc đạt (5 mới), 4,30 giây; cập nhật test RC551 lỗi từ bản gốc theo logic chọn an toàn hiện tại và kiểm tra hành vi trực tiếp. Không phải benchmark ASR thật. Chưa chạy toàn bộ suite, GUI/DPI Windows, model/video thực tế. Chưa có thuật toán tự chọn model/mode theo vùng hoặc hợp nhất nhiều engine, tự chuyển lượt sau duyệt, đồng bộ đa tiến trình. Không tuyên bố tăng độ chính xác thực tế.
- Chi tiết: docs/RC658_ADAPTIVE_MULTI_EVIDENCE_VI.md.

## Nghiệm thu cụ thể
- Hai vùng riêng đã có kết quả đầy đủ: gộp nhóm với ngân sách 0 vẫn trả 2 câu, 0 lượt ASR mới.
- Một vùng có cache đầy đủ, vùng mới không có: chỉ nhận dạng vùng mới nếu ngữ cảnh mới chưa có cache; trong test, 2,7 giây ngữ cảnh giảm còn 1,7 giây.
- Cache rỗng/thiếu một phần không loại bỏ cơ hội nhận dạng theo ngữ cảnh nhóm mới.
- Các kết quả ngữ cảnh nhóm đã có cache vẫn theo hợp đồng RC657; chưa xử lý tối ưu mọi trường hợp tái chia nhóm hoặc đối chứng nhiều model.
