# RC972 – Speaker refinement inference pruning

- Trên nhánh tự động gộp cụm Sherpa, bỏ qua nhóm có tên chuẩn Speaker N nếu không có đối tác đủ số mẫu và không chồng lấn. Không thay đổi luật gộp complete-link hoặc ngưỡng.
- Kiểm tra chất lượng các mẫu trước khi gọi embedding; nếu còn dưới hai mẫu hợp lệ thì bỏ qua nhóm. Các nhóm tên không chuẩn giữ nguyên hành vi đánh số cũ.
- Kiểm thử: 262 đạt, 2 bỏ qua. Xem reports/rc972_regression.log. Ba bài mới: không có đối tác, chỉ có một cặp hợp lệ, thiếu mẫu hợp lệ. Số lượt gọi extractor giả lập giảm từ 6 xuống 4 trong trường hợp ba nhóm; trường hợp không có đối tác giảm từ 4 xuống 0.
- Không có model mới, không thay đổi diarization toàn audio, giới tính, phân vai hình ảnh hoặc ngưỡng similarity. Chưa đo DER, thời gian Sherpa thật, RAM, Windows/Qt/DPI hoặc toàn bộ suite. Số lượt gọi extractor không đồng nghĩa với số suy luận model khi cache trúng.
