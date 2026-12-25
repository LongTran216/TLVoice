# RC589 – Adaptive Speech Alignment (ứng viên mã nguồn)

## Phạm vi thực hiện
- Giữ đường căn chỉnh exact-only cũ cho API độc lập. Tác vụ Biên tập > Timecode > Căn chỉnh theo lời thoại gọi `propose_speech_alignment` mới.
- Bổ sung ứng viên khớp nguyên văn không bị giới hạn bởi timecode cũ của câu liền kề, kiểm tra xung đột cả nhóm trước khi trả đề xuất. Không suy diễn timecode không có word timestamp.
- Khớp gần đúng chỉ với câu chuẩn hóa 8–180 ký tự, câu không quá 15 giây, ứng viên trong cửa sổ cục bộ ±2,5 giây, hai đầu văn bản khớp, độ dài chênh tối đa 2 ký tự, tỷ lệ SequenceMatcher ≥0,88 và không có ứng viên cạnh tranh trong biên 0,08. Không coi tỷ lệ này là độ tin cậy âm học. Mỗi nhánh dò tối đa 64 từ, khoảng ngừng tối đa 1,2 giây.
- Giữ nguyên câu khóa, karaoke, câu không đủ bằng chứng. Loại bỏ các đề xuất gây xung đột với câu giữ nguyên hoặc đề xuất khác, lặp tới khi nhóm hợp lệ. Kiểm tra giới hạn thời lượng video.
- Hộp thoại phân biệt khớp gần đúng; nhóm khớp chính xác được chọn sẵn nếu nhóm hợp lệ. Không tự áp dụng. Chọn thủ công ứng viên gần đúng, nghe so sánh mốc cũ/mới, rồi xác nhận.
- Báo cáo có lý do không đề xuất: bảo vệ, gần đúng thời gian, không đủ bằng chứng, mơ hồ, xung đột. Thêm nút sửa chồng lấn vào báo cáo cấu trúc, tái sử dụng đường xử lý cũ; bảo vệ karaoke trong sửa chồng lấn.
- Không đổi engine AI, không thêm dependency, giữ cơ chế liên kết bản dịch nguyên ngữ.

## Giới hạn
- Đây là căn chỉnh dựa trên word timestamp Whisper, không phải forced alignment CTC/VAD. Chưa tự động đưa offset/drift vào cửa sổ fuzzy; chưa tái cấu trúc pipeline ASR, cache word timestamp dùng chung, tách người nói, kiểm chứng nội dung hay toàn bộ menu. Chưa chuyển bộ lập đề xuất khỏi callback GUI.
- Khớp gần đúng có nguy cơ nhầm với câu tương tự; cần nghe lại. Không có đủ bằng chứng để xử lý lời thoại sai nhiều, câu lặp hoặc câu lệch ngoài phạm vi tìm kiếm. Các trường hợp không xử lý được được giữ nguyên.
- Chưa đo tốc độ suy luận, tỷ lệ lỗi timecode trên video thật hoặc kiểm thử GUI/Windows. PySide6 thiếu trong môi trường hiện tại. Không xác nhận hoàn thiện toàn diện.

## Kiểm thử
- 241 passed, 2 skipped trong 8,57s (nhóm alignment/timing, subtitle quality, production audit và RC liên quan); 63 passed, 2 skipped trong 3,08s (nhóm chọn lọc, giao nhau). 10 bài test RC589 mới; 1188 tệp Python qua AST.
- Đối chứng tổng hợp: câu 10 ký tự sai một ký tự bên trong, cũ 0 đề xuất, mới 1 đề xuất cần duyệt; 2 câu sát nhau lệch 500ms, cũ 1 đề xuất, mới 2. Câu gần đúng bị lặp, câu khóa, karaoke và xung đột dây chuyền bị từ chối trong kiểm thử.
- Chưa chạy toàn bộ test, không có benchmark model thật.
