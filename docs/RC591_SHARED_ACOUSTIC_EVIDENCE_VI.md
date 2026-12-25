# RC591 – Shared Acoustic Evidence

- Chia sẻ word timestamp của lượt Whisper chính trong cùng phiên làm việc, chỉ khi bật Tiếp tục/checkpoint và xử lý hội thoại trực tiếp không lọc PCM, không phục hồi AAC. Chỉ lưu sau tác vụ hoàn tất và GUI chấp nhận kết quả. Tối đa 100.000 từ, một bộ dữ liệu trong RAM, không lưu file mới.
- Đối chiếu chữ ký nguồn và các file model (metadata, không phải SHA nội dung), ngôn ngữ yêu cầu, Beam đã chọn và sensitivity. Không tuyên bố cấu hình giải mã của các preset hoàn toàn giống nhau: chủ ý dùng bằng chứng của lượt chính, chưa bao gồm lời phục hồi hoặc lượt retry. Tắt Tiếp tục nếu cần nhận dạng mới; khi không có cache hợp lệ, chạy luồng cũ.
- Cache hit trả timestamp trước bước chuẩn bị PCM và khởi tạo model; vẫn phải tính căn chỉnh và duyệt đề xuất. Không tự thay timecode hay sửa nội dung.
- 121 test đạt, 2 bỏ qua trong nhóm chọn lọc. Test dùng Whisper giả lập, kiểm tra không gọi decode/model khi cache hit; kiểm tra cache miss, hủy, giới hạn và vô hiệu khi nguồn/model thay đổi. Chưa có test suy luận model thật, khởi động Windows, hồi quy toàn bộ hoặc benchmark end-to-end. Chưa tích hợp VAD/CTC vào căn chỉnh, chưa chuyển phép tính căn chỉnh khỏi luồng UI.
- Không đổi model hay dependency.
