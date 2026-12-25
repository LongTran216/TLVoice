# RC597 – Locked Speaker Anchor Reuse (ứng viên mã nguồn)
- Sau tách câu, chỉ giữ nhãn nhân vật khi mọi cụm người nói trong câu ánh xạ một-một với vai đã khóa. Mỗi ánh xạ cần ít nhất hai mốc không chồng lấn, mỗi mốc ≥600 ms, điểm hỗ trợ ≥0,90, không có vai cạnh tranh. Điểm hỗ trợ không phải xác suất. Không dùng tên cụm Sherpa làm tên nhân vật. Nếu thiếu bằng chứng, tất cả phần của câu vẫn để trống vai.
- Bảo vệ thẻ karaoke ASS, kiểm tra khóa sau thay đổi chỉ số dòng, vô hiệu cache bảng, xác minh dữ liệu và khôi phục snapshot khi cập nhật lỗi; lưu phiên sau khi tách. Báo số câu giữ vai và cần phân vai. Vẫn phải duyệt đề xuất; chưa tích hợp tự động tách vào pipeline Phân vai.
- 361 kiểm thử chọn lọc đạt, 2 bỏ qua (16,14 giây). Chưa có nghiệm thu GUI Windows, suy luận model thật, benchmark độ chính xác hoặc hồi quy toàn bộ. Không thêm model/thư viện.

