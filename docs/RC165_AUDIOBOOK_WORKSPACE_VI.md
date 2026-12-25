# RC165 – Production Stability & Audiobook Workspace

## Sử dụng
1. Mở Sách & Tài liệu và chọn file nguồn.
2. Chọn giọng, kích thước đoạn, chế độ ngữ nghĩa và phát âm như lần xuất trước.
3. Bấm **Xem các đoạn của chương**, nhập số thứ tự chương; kiểm tra số và toàn văn từng đoạn trong hộp thoại chỉ đọc.
4. Nhập đúng một chương tại Phạm vi chương, ví dụ `3`; nhập `2,4-5` tại Tạo lại đoạn.
5. Xuất tài liệu gốc theo chương. Chỉ các đoạn được yêu cầu hoặc checkpoint không hợp lệ được tổng hợp lại. Những đoạn mới được kiểm tra trước khi thay thế; file chương được thay thế sau khi ghép thành công.
6. Để tiếp tục bình thường, xóa phạm vi tạo lại. Tùy chọn này được xóa sau thành công hoặc khi mở tài liệu mới.

## Phạm vi và giới hạn
- Kiểm tra phạm vi trước khi gọi TTS. Chỉ một chương mỗi lượt tạo lại chủ động.
- Không sửa văn bản nguồn. Thay đổi cấu hình chia đoạn có thể đổi số thứ tự đoạn và checkpoint.
- Tạo lại cập nhật cache đoạn dùng chung. Các bản xuất theo phạm vi khác đã hoàn thành vẫn được giữ nguyên; không tự cập nhật những file đã xuất khác.
- Nếu lỗi giữa chừng, file chương cũ vẫn tồn tại, nhưng các đoạn mới đã lưu thành công có thể được dùng ở lượt tiếp theo. Không phải giao dịch rollback toàn bộ các đoạn.
- Hộp thoại kiểm tra đoạn chưa có nghe thử, chỉnh sửa hay timeline riêng. PDF scan cần OCR; kiểm tra chương có thể OCR lại.
- Chưa nghiệm thu Windows GUI, model VieNeu thật, bản đóng gói portable hoặc toàn bộ suite. Worker riêng vẫn chưa hỗ trợ bản frozen như RC164.
- Các tồn đọng RC154–164, proxy, chất lượng phục hồi hình ảnh, quản lý vòng đời worker thích ứng và kiểm chứng đọc thiếu/lặp vẫn chưa hoàn thành.
