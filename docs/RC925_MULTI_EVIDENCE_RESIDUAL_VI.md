# RC925 – Multi-Evidence Residual Intelligence

Kế thừa RC924. Khi nhóm vùng mới không có checkpoint chính xác và một vùng đơn có chứng cứ chưa đầy đủ, giữ các đoạn có timecode gốc hợp lệ từ checkpoint chính và PCM gốc (chế độ deep). Nhánh mới ưu tiên chứng cứ chính, loại bỏ đoạn chồng lấn không đồng nhất, không cắt timecode để ghép. Tính lại phần thiếu, chỉ chiếu kết quả nhận dạng mới vào phần thiếu có thể xử lý (>=100 ms). Báo cáo riêng số vùng tái sử dụng từng phần, độ phủ tăng thêm và xung đột. Tiến trình được giới hạn khi một vùng bị chia thành nhiều phần.

Kiểm thử giả lập: 400/500 ms của vùng A được khôi phục từ hai checkpoint, không gọi ASR, vùng A còn 100 ms và vùng B còn 500 ms. Trường hợp xung đột giữ 200 ms chứng cứ chính, không nhận đoạn chồng lấn. Kiểm thử bổ sung xác minh suy luận mới chỉ chiếu vào vùng thiếu. 380 bài kiểm thử chọn lọc RC870–925 và RC99 đạt (19,48 giây).

Giới hạn: chưa hợp nhất checkpoint ngữ cảnh rút ngắn chưa đầy đủ; chưa thay đổi nhánh ưu tiên chứng cứ hoàn chỉnh RC924; chưa rút ngắn ngữ cảnh PCM gốc mới. Không tăng ngân sách, không yêu cầu model mới. Độ phủ không chứng minh chính xác nội dung. Chưa benchmark ASR thật, Windows/DPI hoặc toàn bộ suite. ZIP mã nguồn, không bao gồm runtime/model.
