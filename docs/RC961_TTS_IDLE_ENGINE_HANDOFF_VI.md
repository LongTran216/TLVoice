# RC961 – TTS Idle Engine Handoff

Khi chuyển giữa các engine VieNeu-TTS, tại biên tác vụ ngoài cùng và dưới MODEL_LOCK, giải phóng SDK khác đang được theo dõi trong danh sách idle trước khi kiểm tra RAM. Không giải phóng engine mục tiêu, không can thiệp trong scope lồng nhau, không đổi tham số suy luận hay model. Đổi lại, luân phiên giữa nhiều engine có thể cần nạp lại SDK; ưu tiên RAM cho máy CPU-only 16 GB. Chỉ áp dụng engine được tts_idle theo dõi, không quản lý tiến trình khác.

Kiểm thử SDK và RAM giả lập: engine cũ chiếm RAM khiến khả dụng 1 GiB, sau giải phóng mô phỏng 8 GiB; engine mới nạp thành công; lượt tiếp theo dùng lại. Không phải đo RAM thực tế. Kiểm thử scope lồng nhau và dữ liệu đầu vào không hợp lệ. Hai nhóm hồi quy 63 + 99 = 162 bài đạt. Bài RC186 cũ chọn nhầm thư mục .export-locks, tái hiện trên RC960; sửa tiêu chí tìm thư mục có progress.json, giữ nguyên assertions giao dịch. Xem reports/rc961*.log.

Chưa kiểm thử model thật, tốc độ TTS/ASR, RAM thực tế, Qt, Windows 11/DPI hay toàn bộ suite. Không cần model/phụ thuộc mới. ZIP mã nguồn không chứa runtime/model offline.
