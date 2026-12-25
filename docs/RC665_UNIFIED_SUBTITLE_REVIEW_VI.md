# RC665 – Unified Subtitle Review Workspace

Nền: RC664. Không thêm model hoặc thư viện.

- Phục hồi lời thoại và kiểm chứng nội dung dùng cùng SubtitleReviewWorkspace: bảng trước/sau, timecode, cảnh báo, chọn toàn bộ/bỏ chọn/chọn ít nghi vấn, đếm lựa chọn, báo cáo thu gọn và nghe trực tiếp qua CueAudition, tự dừng khi đóng.
- Không tự đánh dấu các đề xuất nội dung là an toàn; mọi thay đổi chữ cần nghe đối chứng. Phục hồi giữ quy tắc phân loại RC664.
- Bảng timecode vẫn riêng để giữ so sánh mốc cũ/mới và kiểm tra chồng lấn; bổ sung kích thước theo màn hình và số lượng lựa chọn.
- Kiểm chứng nội dung được ghi lịch sử hoàn tác theo lượt qua committed_edit. Phục hồi snapshot bảng khi ghi câu mới hoặc sắp xếp thất bại. Kiểm tra khóa và dữ liệu nguồn trước khi áp dụng vẫn giữ nguyên.
- Cập nhật bộ giả lập kiểm thử RC595 cho lớp review mới, giữ nguyên các tình huống giao dịch. Giữ nguyên giới hạn ASR.

Kiểm thử hồi quy chọn lọc: 128 đạt, 2 bỏ qua (thiếu PySide6); 3 trường hợp mới đạt, 1 GUI mới bỏ qua. Xem reports/RC665_SELECTED_TESTS.txt.

Giới hạn: Chưa hợp nhất ba loại đề xuất vào một danh sách hay giao dịch liên loại. Chưa tách thời gian ASR khỏi chờ duyệt trong báo cáo toàn pipeline. Chưa nghiệm thu GUI Windows/DPI, model thật, tốc độ/WER/CER, toàn bộ bộ kiểm thử. Không khẳng định tăng tốc nhận dạng.
