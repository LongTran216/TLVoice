# RC916 – Điều phối bằng chứng chọn lọc

- Hai kết quả ngữ cảnh phải hợp lệ, thống nhất nội dung và timecode; VAD phủ ít nhất 50% khoảng câu. Chỉ chế độ chọn lọc được bỏ lượt ASR riêng trùng lặp.
- Nghi thiếu từ tiếng Trung chuyển vào luồng CTC kiểm chứng hiện có; nếu CTC thiếu model hoặc ngân sách thì ứng viên vẫn chưa được xác minh. Xung đột nội dung khác đưa vào báo cáo cần nghe, giữ nguyên câu. Không tự xác nhận bản chép đúng.
- VAD không chứng minh nội dung. PCM chính xác bằng 0 vẫn được ưu tiên bảo vệ. Chế độ sâu và bằng chứng không đủ giữ luồng cũ.
- 194 kiểm thử chọn lọc đạt, 8 ca RC916 mới. Bốn lỗi kiểm thử RC585 cũng xảy ra trên RC915 do fixture PCM bằng 0; đổi fixture sang PCM khác 0, thêm ca riêng kiểm chứng im lặng. Không benchmark model ASR/CTC thật, không nghiệm thu Windows Qt.
- Giữ nguyên giao diện ghép RC912 và xuất PCM RC914, không thêm model.
