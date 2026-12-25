# RC1001 — Failed Model Reacquisition

Kế thừa RC1000. Khi tác vụ con thất bại sau khi dùng Whisper hoặc RapidOCR, lần acquire tiếp theo trong cùng phạm vi tác vụ loại lease lỗi trước khi tra cứu. Không hủy cưỡng chế các tham chiếu đang tồn tại; model mới vẫn qua bảo vệ nạp model hiện có. Sau khi loại cache lỗi, xóa cờ tương ứng để cache mới hợp lệ có thể tái sử dụng. Nếu không acquire lại, RC1000 vẫn thu hồi cache khi kết thúc phạm vi ngoài.

Kiểm thử mới: hai engine, nạp lại thành công và thất bại (4 trường hợp). Hồi quy: 248 passed in 23.48s. Model giả lập, không đo RAM cao điểm hoặc thời gian nạp model thực. Tham chiếu cũ có thể giữ RAM đồng thời với model mới. Không thay đổi ngưỡng RAM, TTL, model hoặc dependency. Không đảm bảo các tham chiếu cũ được gọi trực tiếp ngoài acquire đã được cách ly. Chưa nghiệm thu Windows/Qt/DPI, WER/DER hoặc toàn bộ suite. Chưa hoàn thành toàn bộ phạm vi consolidation.
