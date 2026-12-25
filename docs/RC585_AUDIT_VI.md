## RC585 – Recovery Evidence Integrity (candidate)

- Pipeline chọn lọc báo cáo chính xác các phần khoảng trống không có VAD, kể cả khi phần khác đã được lên lịch; vùng VAD dưới 200 ms được báo cáo riêng, không tự suy luận thêm.
- API audit_coverage ở chế độ selective/contextual giữ câu tin cậy cao nếu khoảng trống nội câu có bằng chứng VAD; không tự sửa nội dung. Pipeline chính chọn lọc vẫn dùng recover_selectively; không tuyên bố thay đổi định tuyến chính.
- Kiểm tra hủy sau khi cấp quyền Whisper recovery, trước transcribe.
- 251 test mở rộng đạt trước chỉnh sửa nhãn báo cáo cuối; 13 test chạy lại đạt sau chỉnh sửa cuối. Hai nhóm giao nhau. 1184 tệp Python đạt kiểm tra cú pháp. Hồi quy toàn bộ bị ngắt khoảng 12%, chưa thấy lỗi trong phần chạy. Chưa nghiệm thu GUI/DPI, RAM, model thực tế Windows; không có benchmark toàn tác vụ. Không thêm model/thư viện.
