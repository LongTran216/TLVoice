# RC701 – Adaptive Recovery Continuation
Nguồn: ZIP RC700 do người dùng cung cấp. Phạm vi rà soát: cấu trúc kho, cơ chế hoàn thiện phụ đề, lập lịch phục hồi, checkpoint, đường gọi giao diện và hồi quy gần đây. Không phải kiểm toán từng dòng toàn bộ 405 mục src/vnvoice.

## Sửa đổi
- Một lượt không giảm độ thiếu không còn chặn các cửa sổ chưa thử. Giữ ngân sách 2 lượt, 45 giây mục tiêu và tối đa 12 vùng mỗi lượt; không thử trùng trong cùng phiên.
- Kết quả rỗng tự chuyển sang lượt còn khả dụng, không mở hộp thoại trung gian. Kết quả không được áp dụng sau khi duyệt cũng chuyển tiếp, nhưng không ghi bằng chứng dừng âm học.
- Checkpoint dừng chỉ ghi nếu lượt trả về có bằng chứng hoàn thành theo RC700 và cửa sổ của chính lượt đó phủ toàn bộ vùng nghi thiếu hiện tại. Không coi vùng thiếu là khoảng lặng. Không tổng hợp nhiều lượt thành bằng chứng hoàn thành nếu chưa xác minh từng lượt.
- Vô hiệu hóa checkpoint dừng và pipeline phiên cũ (không xóa cache ASR hoặc dữ liệu người dùng). Tôn trọng lựa chọn tắt resume khi đọc/ghi checkpoint lượt đã duyệt.
- Giữ duyệt trước khi sửa phụ đề; không tự xuất, không đổi model hoặc phụ thuộc.

## Kiểm thử
26 passed nhóm trực tiếp; 132 passed, 3 skipped nhóm RC670–701 (có giao nhau, không cộng số). Compileall thành công. Suite toàn bộ đã khởi chạy nhưng không hoàn thành trong giới hạn chạy. Chưa kiểm tra Qt/Windows thực tế, model inference, CER/WER, RTF, DPI, TTS/OCR end-to-end. Gói là mã nguồn, không có model/runtime offline đầy đủ.

## Mô phỏng
Vùng nghi thiếu 100 giây, ngân sách 45 giây/lượt: RC700 có thể dừng sau 45 giây nếu không cải thiện; RC701 xét thêm 45 giây không trùng, 10 giây còn lại vẫn chưa thử. Đây là độ bao phủ lịch xử lý, không phải độ chính xác nhận dạng hoặc thời gian thực thi.

## Hướng tiếp theo
Ledger theo từng vùng đã thử/chưa thử/bị hoãn xuyên phiên; phân bổ ngân sách theo bằng chứng VAD và chi phí; benchmark trên audio có nhãn trước khi tự động áp dụng bất cứ sửa đổi nào. Kiểm toán riêng TTS, phân vai, timeline, OCR, dịch và tác vụ nền chưa hoàn tất trong lần này.
