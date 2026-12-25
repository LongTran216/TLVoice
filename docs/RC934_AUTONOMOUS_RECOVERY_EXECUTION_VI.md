# RC934 – Autonomous Recovery Execution Controller
Khi không đủ ngân sách cho ngữ cảnh đầy đủ hoặc rút ngắn, tra cứu chứng cứ từng phần hợp lệ từ checkpoint, giữ timecode và chỉ lập lịch phần còn thiếu từ 100 ms. Giữ ưu tiên câu hoàn chỉnh nếu ngữ cảnh đầy đủ khả thi. Không cấp thêm ngân sách, không đổi model. Nếu vẫn không đủ, giữ đề xuất từng phần và báo vùng chưa giải quyết. Chỉ áp dụng vùng đơn chế độ balanced/deep có checkpoint liên kết phù hợp. Các khoảng nhỏ vẫn được giữ trong báo cáo độ phủ chính xác.

Đối chứng ASR giả lập: vùng 500 ms, cache 300 ms, ngân sách 1 lượt / 1 giây. RC933 hoãn toàn vùng; RC934 tái sử dụng 300 ms và suy luận phần 200 ms với ngữ cảnh 1 giây. Với ngân sách 0,5 giây, giữ 300 ms, không gọi ASR mới. Chưa xác nhận chất lượng model thật, benchmark Windows/DPI hay toàn bộ suite.

Kiểm thử chọn lọc RC870–RC934 và RC99: 403 passed in 22.69s. Xem reports/rc934_regression.log.
