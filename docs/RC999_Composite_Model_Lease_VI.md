# RC999 – Composite Model Lease

Kế thừa RC998. Resource runtime theo dõi hoạt động Whisper/RapidOCR trong cả tác vụ tổng hợp, không chỉ tên tác vụ tương thích trực tiếp. Khi hoàn thành, chỉ cache thực sự được sử dụng được gia hạn; khi lỗi, cache đã sử dụng được thu hồi. Không thay đổi TTL, ngưỡng RAM, model, hay thuật toán nhận dạng. Tác vụ cache-only Sherpa không gia hạn lease.

Kiểm thử giả lập: 4 trường hợp mới (hai engine, thành công/lỗi). Đồng hồ giả lập từ 100 đến 200 giây, TTL 90 giây, kiểm chứng mốc giữ cache là 200 thay vì 100. Bộ hồi quy 112 bài đạt. Lần chạy đầu phát hiện lượt reclaim không cần thiết khi hủy Sherpa; đã sửa và chạy lại. Chưa đo RAM/CPU, thời gian nạp model thật, Windows/Qt/DPI, WER/DER hoặc toàn bộ suite. Không có model hoặc dependency mới.
