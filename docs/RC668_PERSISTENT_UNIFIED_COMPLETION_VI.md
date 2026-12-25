# RC668 – Persistent Unified Completion Pipeline

Nền RC667. Không bổ sung model hay phụ thuộc.

## Sử dụng
1. Mở đúng video và phụ đề nguyên ngữ, chọn Whisper, ngôn ngữ cụ thể; bật Tiếp tục để dùng checkpoint.
2. Biên tập → Hoàn thiện phụ đề → Thu thập tự động và duyệt chung. Xác nhận một lần. Nếu chưa có bản đồ lời nói hợp lệ, quét trước; sau đó thu thập nhóm phục hồi (12 cửa sổ / 45 giây đích tối đa theo bộ chọn ưu tiên), timecode (một tác vụ), nội dung ưu tiên (32 câu / 120 giây đích tối đa). Không sửa bảng trước khi duyệt. Bỏ qua nhóm đã thu thập, kể cả nhóm rỗng. Khi cả ba nhóm hoàn thành, mở cửa sổ duyệt tập trung nếu có đề xuất. Nếu hết ngân sách, vùng chưa xử lý vẫn tồn tại. Giới hạn trên là kế hoạch đích, không phải thời gian thực chạy hay giới hạn toàn bộ audio có ngữ cảnh.
3. Chọn toàn bộ, theo loại, ít nghi vấn hoặc bỏ chọn, nghe nguồn và kiểm tra xung đột. Giao dịch hỗn hợp RC667 vẫn chặn lựa chọn xung đột và yêu cầu snapshot hiện tại. Không tự xuất.
4. Nếu tắt ứng dụng, khôi phục đúng phiên video/phụ đề với cùng ID dòng, model, ngôn ngữ, cấu hình và bật Tiếp tục; mở Hoàn thiện phụ đề, chọn Tiếp tục thu thập hoặc Duyệt tập trung. Nhóm dở dang không được ghi nhận hoàn thành. Hủy thu thập để bỏ checkpoint tương ứng. Sau khi áp dụng, các đề xuất chưa chọn phải kiểm chứng lại trên snapshot mới.
5. Tác vụ Hoàn thiện từng bước RC667 vẫn có trong nhóm nâng cao. Có thể thu thập thủ công từng nhóm khi cần.

## Lưu trữ và bảo vệ
- Cache cục bộ `subtitle_completion/mixed_review` dưới PROJECT_DIR, JSON có checksum, ghi nguyên tử, tối đa 1 MiB mỗi tệp. Chứa nội dung đề xuất và nội dung đối chiếu; không tải lên dịch vụ ngoài. Chỉ lưu khi bật Tiếp tục và xác định được model/nguồn. Nếu ghi thất bại, báo chỉ lưu RAM. Không khôi phục dữ liệu hỏng hoặc dữ liệu không khớp snapshot. Từ chối kiểu dữ liệu sai và thông tin hiển thị không khớp đề xuất.
- Không coi kết quả nội dung chưa duyệt là bằng chứng hoàn thành trong phiên thu thập; bằng chứng khớp chữ vẫn lưu như cũ. Callback chỉ chuyển nhóm khi snapshot còn hợp lệ và tác vụ đã kết thúc; hủy/lỗi dừng chuỗi tự động. Không tự lặp nhóm đã thu thập.
- Nền giao dịch RC667 giữ rollback bảng khi lưu phiên lỗi. Checkpoint đề xuất không phải giao dịch bền vững đa tệp; không bảo đảm khi mất điện đúng thời điểm áp dụng. Không tự sửa xung đột.

## Kiểm thử và giới hạn
- Kiểm thử chọn lọc Linux/Python: xem reports/rc668_regression.log. Các bài mới kiểm tra lưu/đọc ba loại, nhóm rỗng, snapshot/model đổi, cache lỗi, dữ liệu hiển thị sai, ghi lỗi, điều phối nhóm và callback giả lập.
- Chưa nghiệm thu GUI Windows 11/DPI hoặc nhận dạng thật; chưa chạy toàn bộ bộ test. Không có benchmark tốc độ ASR hay WER/CER thực tế. Không yêu cầu model mới. Không tự động kiểm chứng lại toàn bộ sau giao dịch; quay về trung tâm để đánh giá snapshot mới. Chưa phân nhóm xung đột tự động, chưa tách số đo thời gian ASR khỏi chờ duyệt, chưa quản lý tổng dung lượng cache hoặc đồng bộ đa tiến trình. Các đề xuất cũ gắn với snapshot chính xác, không khôi phục nếu ID dòng hoặc cấu hình khác. Không khôi phục chính xác giữa lượt suy luận.
