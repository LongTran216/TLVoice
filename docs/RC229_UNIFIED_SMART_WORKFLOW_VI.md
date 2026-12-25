# RC229 – Unified Smart Workflow

Nguồn RC228, phiên bản 18.0.6rc229. Không thêm phụ thuộc, không đổi mô hình hay thông số nhận dạng/TTS. Phạm vi thực hiện là lớp quản lý tác vụ và hàng đợi hiện có, không phải thay toàn bộ hệ thống workflow.

## Thay đổi
- JobStore: đọc get/list/resumable không mở BEGIN IMMEDIATE, list/resumable dùng một SELECT thay vì truy vấn từng ID; bổ sung chỉ mục created_at và state/updated_at, tự tạo khi mở DB cũ. Đọc danh sách trả về snapshot của một câu SELECT. SQLite vẫn có thể chờ do I/O hoặc khóa schema; RLock nội bộ vẫn giữ khi truy vấn.
- Claim có tùy chọn start=True để gán owner và chuyển running trong một giao dịch cho handler không có bước validate riêng. Các đường gọi TaskRunner, TaskSupervisor và GUI audit sử dụng tùy chọn này. Cancel được quyết định và cập nhật cùng giao dịch; yêu cầu khi completed/finalizing không đổi trạng thái. TaskSupervisor vẫn có cơ chế Event riêng khi đang xác minh đầu ra.
- Owner token được truyền vào các ghi checkpoint và transition của các runner/audit; token cũ không thể ghi đè dữ liệu của owner mới. Giữ API owner tùy chọn để tương thích các caller quản trị cũ: không phải cơ chế phân quyền chống ứng dụng bên ngoài chỉnh DB. GUI audit không lưu tham số nhạy cảm và không phải checkpoint có thể chạy lại.
- Batch: InterruptedError làm paused, ghi lý do và dừng toàn hàng đợi kể cả khi worker không đặt Event. Resume vẫn là thao tác rõ ràng do người dùng thực hiện; tái sử dụng video đã hoàn thành nếu chữ ký đầu vào/đầu ra/cấu hình còn hợp lệ. Giữ xử lý TTSMemoryPause và cơ chế checkpoint theo từng engine; lỗi thông thường vẫn có thể tiếp tục video kế tiếp như cũ.

## Kiểm thử
- 178 test chọn lọc đạt (Linux, Python 3.13.5), xem reports/rc229_selected_tests.txt. 4 test mới kiểm tra snapshot khi writer chưa commit, owner cũ, cancel liên instance tại finalizing, và dừng/resume batch khi không có Event. Không chạy toàn bộ suite.
- Benchmark riêng 500 bản ghi giả lập, cùng một SQLite WAL, 7 lần mỗi bản: RC228 median 133.082 ms, RC229 median 2.606 ms. Chỉ đo JobStore.list, không đại diện tốc độ GUI hoặc mô hình AI. Xem reports/rc229_history_benchmark.txt.

## Tồn đọng và RC230
- Chưa hợp nhất tất cả task runner/engine checkpoint thành một hàng đợi có thể chạy lại; chưa triển khai tự động resume audiobook, điều phối RAM/CPU thích ứng sâu, cache fit toàn cục, quét thủ công/đối chiếu thư viện khỏi GUI, dự báo ETA mới, hoặc tối ưu suy luận model.
- Chưa xác nhận độ chính xác ASR/TTS, tốc độ đầu cuối, GUI Windows 11/DPI, Python 3.11, hoặc Portable Offline. Không công nhận production-ready. RC230 cần đo cùng nguồn/model/cấu hình, cold/warm RTF, RAM, CER/WER, lỗi timecode, kiểm tra GUI DPI 100/125/150/175/200%, chạy suite đầy đủ và thử đóng gói offline trên máy mục tiêu.
