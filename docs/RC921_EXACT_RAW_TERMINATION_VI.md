# RC921 – Exact Raw Replay Termination
Kế thừa RC920. Khi primary context hoàn tất với route `raw_fallback`, primary đã dùng PCM gốc và cùng cấu hình decoder deep. Raw retry mới trên đúng context đó là dư thừa. RC921 vẫn ưu tiên đọc và kiểm chứng raw checkpoint đã tồn tại trước khi xét bỏ lượt decode mới. Không tái tạo bộ lọc cho route fallback đã biết; không đánh dấu vùng còn thiếu là im lặng hoặc đã phục hồi. Các route khác vẫn qua cơ chế distinct và giới hạn ngân sách cũ. Đối với view đã biết tương đương, phân loại tương đương trước khi xét ngân sách. Báo cáo `raw_identical_primary_skips` đếm context bị bỏ lượt lặp, `raw_identical_primary_context_ms` là tổng thời lượng context liên quan, không phải thời gian chạy hoặc lượng audio chắc chắn tiết kiệm trong mọi điều kiện ngân sách.

## Kiểm thử
- 390 kiểm thử hồi quy chọn lọc đạt, 0 lỗi (20,21 giây); sau đổi tên trường báo cáo, 3 kiểm thử RC921 chạy lại đạt.
- Đối chứng ASR giả lập: primary fallback được lưu, phiên sau bộ lọc trả một view khác biệt. RC920 gọi thêm 1 lần / 1,7 giây audio; RC921 0 lần / 0 giây; cả hai còn 500 ms chưa giải quyết. Không chứng minh ASR thật nhanh hơn trên toàn bộ video.
- Không bổ sung model, thư viện hay thay đổi giới hạn ngân sách. Chưa triển khai bộ phân bổ ngân sách mới cho các context khác biệt; chưa nghiệm thu full suite, Windows/DPI hoặc model thật.
