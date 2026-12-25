# RC209 – Unified Subtitle Workspace

- Menu Biên tập có một lệnh Dời timecode: chọn phạm vi câu đã chọn hoặc toàn bộ, gọi lại đường xử lý đã có bảo vệ khóa, giới hạn, liên kết và hoàn tác. Hai thuật toán dịch chuyển được giữ riêng vì điều kiện khác nhau. Kéo nhóm trên timeline không thay đổi.
- Kiểm tra & báo cáo mở kết quả kiểm tra cấu trúc hiện tại, kể cả khi không có cảnh báo, và cho mở lịch sử. Nếu chưa có phụ đề, mở lịch sử trực tiếp. Không chạy AI.
- Tối ưu timecode nhóm căn chỉnh theo lời thoại và sửa chồng lấn nhỏ; vẫn là hai lệnh độc lập, không tự sửa khi kiểm tra.
- Liên kết phụ đề gốc chuyển ra menu Biên tập. Bỏ đối tượng nút xuất ẩn dư thừa.
- Dùng chung _LazyRegionModel cho nhận dạng vùng timestamp từ và kiểm chứng nội dung. Cache hit đầy đủ không lấy model, không release model chưa lấy. Giữ nguyên key, thông số nhận dạng và kiểm tra nguồn.
- Cập nhật phiên bản portable; giữ nguyên RC207/208.

Kiểm thử chọn lọc 70 đạt (6 trường hợp RC209), bao gồm dispatch phạm vi qua đối tượng mô phỏng và WAV thật với ASR mô phỏng. Ba file kiểm thử cấu trúc cũ cập nhật để phản ánh menu mới; các kiểm thử bảo vệ dịch chuyển vẫn giữ. Không có PySide6 hoặc model thực tế, chưa chạy suite đầy đủ hoặc nghiệm thu Windows.

Tồn đọng: trung tâm lập kế hoạch AI chung (chưa hợp nhất suy luận ASR/Sherpa/CTC), tái cấu trúc câu sát nhau, đồng bộ danh tính người nói, khôi phục câu thiếu, tự phục hồi RAM, cache quota, portable và benchmark thực tế. Không coi việc nhóm menu là hoàn thiện engine tối ưu phụ đề tự động.
