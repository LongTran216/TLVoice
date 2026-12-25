# RC1086 – Nền tảng vòng đời tác vụ GUI

**18.0.268rc1086 — ứng viên mã nguồn tích hợp. Chưa chứng nhận phát hành.**

Nối hàng đợi GUI hiện hữu với JobStore SQLite, không thay engine, không tạo hệ quản lý tác vụ thứ hai. Giữ lại các thay đổi Closure Candidate. Nhận dạng và phân vai vẫn dùng hợp đồng outcome riêng của engine.

## Vòng đời

- Enqueue: ghi ticket ID, loại tác vụ, thời gian và owner tiến trình trước khi đưa callable vào FIFO RAM. Nếu DB lỗi thì không khởi chạy công việc chưa ghi nhận; thông báo cho người dùng.
- Chờ: trạng thái queued bao gồm chờ worker hoặc tài nguyên dùng chung. Không lưu API key, tham số callable, nội dung nguồn.
- Running: claim ticket nguyên tử theo ID/token/process/kind; heartbeat hiện hữu; job khác không thể claim thông qua API resume tổng quát.
- Finalizing: worker trả kết quả và ghi engine_outcome + publication_state=pending trong một giao dịch. Đây chưa phải việc áp dụng kết quả GUI thành công.
- Publication: callback GUI chạy xong, outcome công bố được ghi và chỉ completed mới có progress=1. Lỗi sau xử lý ghi failed, không ghi thông điệp lỗi nhạy cảm vào ticket. Giữ needs_review, incomplete, paused thay vì nâng cấp lên completed.
- Hủy danh sách chờ: giao dịch cả nhóm; nếu một ticket không còn hợp lệ, không xóa nhóm khỏi RAM và không hủy nửa chừng.
- Khởi động lại: owner chết hoặc PID được tái sử dụng thì ticket queued/running/finalizing được đánh interrupted; ticket sống không bị đánh cắp. Ticket không thể tự replay vì không có callable/args.
- Dashboard: gộp lịch sử thực thi với lịch sử đầu ra hiện hữu, phân biệt hai nguồn, không coi file đầu ra là trạng thái xác nhận tác vụ. Đọc trong worker snapshot sẵn có. Nhật ký API/cũ không khẳng định GUI đã áp dụng; không đưa ticket session-bound vào danh sách resume tổng quát.

JobStore cũ được bổ sung cột volatile với giá trị mặc định 0. Các job bền vững trước đó không đổi cơ chế checkpoint/claim/resume. Resume ASR/TTS/truyện dài/batch vẫn do dữ liệu checkpoint chuyên biệt và điều kiện riêng quyết định; không tự khởi tạo lại job từ audit. Đồng bộ GUI được kiểm tra bằng AST harness không Qt; không thay cho test signal/event loop thật.

## Quy trình nghiệm thu Windows

1. Giải nén thư mục mới. Sao lưu data directory của bản đang dùng; dùng hồ sơ thử riêng (VNVOICE_DATA_DIR).
2. Cài/chạy theo docs/RC1086_ACCEPTANCE_CLOSURE_VI.md. Chạy VERIFY_RC1086.bat, kiểm tra nhóm task_lifecycle.
3. Trong GUI: xếp 3 công việc khác nhau, mở mục Tác vụ, xác nhận hàng chờ và thứ tự FIFO; có thể dùng công việc nhỏ trước khi thử video thật.
4. Hủy hàng chờ khi đóng cửa sổ, xác nhận không còn tác vụ đã hủy khởi chạy. Chạy lại và tắt ứng dụng bất thường trong khi xử lý tệp thử; mở lại kiểm tra interrupted và không tự replay.
5. Xác nhận ASR chưa đủ bằng chứng không hiển thị Hoàn thành; thao tác công bố kết quả; kiểm tra review/paused giữ đúng trạng thái.
6. Khi callback mở hộp thoại modal, worker có thể kết thúc nhưng công việc tiếp theo chưa được bắt đầu trước khi callback hoàn tất.
7. Thử trên Windows 11 CPU-only 16GB: 100/125/150/175/200% DPI, độ trễ enqueue, lock contention, phím hủy, SQLite migration và nghiệm thu tất cả tính năng cũ; sau đó full regression/model corpus/Portable Offline.

## Giới hạn và quyết định
- Ticket ghi đồng bộ vào SQLite với timeout 250ms cho GUI; không đo được độ trễ trên ổ đĩa Windows thật. Dashboard retry khi đọc DB lỗi. Không báo công việc được nhận nếu ghi hàng chờ thất bại.
- Audit không phải undo/rollback kết quả đã áp dụng vào dự án, không đảm bảo exactly-once xuất file qua sự cố tiến trình. Nếu callback đã thay đổi dự án rồi ghi audit lỗi, cần kiểm tra dự án trước khi chạy lại. Không ghi tiến độ phần trăm giả vào job store; thanh tiến độ live hiện hữu giữ nguyên.
- Chưa hợp nhất mọi workflow/engine thành một kiểu job có payload replayable; callback không có outcome định dạng chuẩn vẫn chỉ biết đã trả về, không xác nhận chất lượng đầu ra. Không đổi thuật toán ASR, phân vai, TTS, dịch, render ở vòng này.
- Không thay đổi số RC; không chứng nhận release khi thiếu dependency lock Windows, full pytest, GUI trên máy đích, benchmark model thật hoặc Portable sạch.

Báo cáo mới nhất: reports/rc1086_unified_task_candidate. Báo cáo Closure trước là lịch sử của fingerprint khác.
