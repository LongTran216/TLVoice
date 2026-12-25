# RC57 — Adaptive Performance & Responsive Workspace

Nền: ZIP RC56 do người dùng gửi. Phiên bản 18.0.6rc57. Không thêm dependency bắt buộc; Windows 11, Python 3.11, CPU-only vẫn là môi trường mục tiêu.

## Thay đổi đã triển khai
- `subtitle_ai.py`: lazy load Whisper. Khi primary/retry/gap checkpoint đầy đủ và hợp lệ, không khởi tạo model Whisper. Nếu thiếu bước cần inference, khởi tạo một lần trong tác vụ. Không thay đổi tùy chọn nhận dạng hay timecode. Vẫn trích PCM, tính khóa và kiểm tra model đã cài. Khóa checkpoint ASR hiện chứa phiên bản ứng dụng, nên lần đầu chuyển từ RC56 có thể không dùng lại cache ASR cũ.
- `performance_monitor.py`: lấy mẫu mỗi giây của tổng RSS tiến trình GUI và tiến trình con; RAM hệ thống khả dụng thấp nhất; số mẫu. RSS có thể tính trùng vùng chia sẻ và không phải đỉnh tuyệt đối. Tiến trình con sống ngắn có thể không được lấy mẫu. Thiếu psutil hoặc quyền truy cập: số liệu có thể thiếu, không được coi là RAM 0. Không lưu tham số nguồn, văn bản hoặc API key.
- `gui_task_runtime.py`: thêm telemetry vào báo cáo thực thi thành công, lỗi và hủy; tác vụ bị chặn trước khi chạy không có mẫu. Giữ khóa liên tiến trình và heartbeat. Thời gian tính từ bắt đầu scope, không phải inference riêng lẻ.
- `performance_view.py`: tab Tác vụ → Hiệu năng. Bảng 6 cột, đọc theo yêu cầu, hỗ trợ báo cáo cũ (không có RAM hiển thị dấu gạch). Tối đa 100 báo cáo thực thi trong 300 báo cáo chất lượng gần nhất. Không tự làm mới để tránh I/O thừa.
- `resource_runtime.py`: tái sử dụng cùng mẫu RAM cho ngân sách CPU tại Trung tâm tác vụ, giữ ngưỡng RC56.
- Hướng dẫn sử dụng bổ sung cách đo.

## Nghiệm thu
80 đạt, 4 bỏ qua trong nhóm 84 bài chọn lọc; compileall thành công. Kiểm thử giả lập xác nhận 1 lần nạp model cho lần chạy mới, 0 lần nạp bổ sung khi resume đầy đủ, 1 lần nạp khi chạy không checkpoint. Chưa kiểm thử GUI Windows, inference thật hay RAM đỉnh trên máy đích. Không có phần trăm tăng tốc được xác nhận.

## Cách benchmark
1. Dùng cùng video, phiên bản model, cấu hình, ổ đĩa, profile CPU. Đóng ứng dụng khác.
2. Chạy mới ba lần ở mỗi phiên bản (thư mục đầu ra riêng, không tái sử dụng checkpoint), ghi thời gian; dùng Task Manager hoặc công cụ giám sát ngoài cho RC55/RC56 vì không có telemetry RAM tương đương.
3. Chạy lại với checkpoint đầy đủ; so riêng phép đo resume và chạy mới. RC57: mở Tác vụ → Hiệu năng → Đọc báo cáo hiệu năng.
4. Đối chiếu chất lượng và thời lượng đầu ra trước khi kết luận tăng tốc. Không so trực tiếp batch khác engine dịch.

## Tồn đọng, không đánh dấu hoàn thành
- Tái cấu trúc toàn bộ main.py, DPI và responsive thực nghiệm; hiện mới tách tab Hiệu năng.
- Bộ điều phối động cho các engine đang chạy, quản lý vòng đời model toàn cục, tối ưu ONNX/VieNeu, ASR/OCR mới, cache media giữa các tác vụ, đo RTF/FPS tự động và thống kê so sánh phiên bản.
- Nghiệm thu Windows 11 + model thật và Portable Offline. Giữ toàn bộ backlog trước đó.
