# RC667 – Intelligent Unified Review Director

Nền RC666. Không cần model hoặc phụ thuộc mới.

## Cách sử dụng
1. Biên tập → Hoàn thiện phụ đề → Thu thập đề xuất (hội thoại nguyên ngữ).
2. Chạy từng tác vụ Quét / phục hồi, Kiểm chứng ưu tiên hoặc toàn bộ, Căn chỉnh timecode. Trong chế độ thu thập, kết quả không sửa bảng phụ đề ngay; mỗi loại giữ lượt kết quả gần nhất, kể cả lượt rỗng.
3. Mở lại Hoàn thiện phụ đề → Duyệt tập trung. Lọc Thiếu lời / Nội dung / Timecode, chọn toàn bộ (bao gồm dòng ẩn), chọn các dòng đang hiện, ít nghi vấn hoặc bỏ chọn. Nghe nguồn trước khi áp dụng.
4. Kiểm tra xung đột. Xung đột chặn toàn bộ lựa chọn; bỏ chọn đề xuất xung đột và kiểm tra lại. Sửa nội dung và timecode cùng câu cần đối chứng lại.
5. Áp dụng. Kiểm tra lại snapshot, khóa vai, kết quả dự kiến; cập nhật trong một giao dịch với rollback và lịch sử hoàn tác hiện có. Nếu lưu snapshot phiên thất bại, rollback bảng. Chế độ thu thập kết thúc sau áp dụng; đề xuất chưa chọn phải tạo lại vì snapshot đã đổi.
6. Hủy thu thập nếu muốn quay lại luồng riêng. Không chạy pipeline tự động cùng lúc với thu thập.

## Phạm vi bảo vệ
Nguồn, trạng thái bảng, cấu hình nhận dạng, độ nhạy, thời lượng và khóa vai được kiểm tra. Không áp dụng vào bản dịch đã liên kết. Không bỏ placeholder trong giao dịch hỗn hợp; các vùng chồng lấn phải giải quyết riêng. Dữ liệu phiên được lưu bằng cơ chế atomic save có sẵn; chưa phải giao dịch bền vững đa tệp cho casting, cache và mọi dữ liệu dự án. Hoàn tác chịu giới hạn bộ nhớ lịch sử hiện hữu.

## Giới hạn
Thu thập thủ công từng công đoạn, danh sách đề xuất chỉ trong RAM; chưa có tự thu thập cả ba loại trong pipeline, chưa khôi phục danh sách hỗn hợp sau khởi động, chưa đo riêng thời gian suy luận và chờ duyệt. Chưa chứng minh hiệu năng hay độ chính xác ASR. Kiểm thử Python trong môi trường Linux; GUI Windows 11, DPI, model thật và toàn bộ bộ test chưa nghiệm thu. Các ngưỡng/luồng ASR của RC666 được giữ nguyên.
