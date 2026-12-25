# RC659 – Adaptive Recognition Strategy Director

- Trung tâm hoàn thiện phụ đề: nhóm tác vụ theo mục đích, bố cục hai cột khi đủ chiều rộng theo font metrics, một cột khi hẹp; đưa bước đề xuất lên đầu, chi tiết báo cáo mặc định thu gọn, nút Đóng cố định. Không bỏ tác vụ; giữ kiểm tra snapshot trước khi chạy.
- Gợi ý từ trạng thái có cấu trúc: quét khi thiếu bản đồ; phục hồi khi còn vùng độc lập; xem timecode trước nếu chỉ còn vùng sát biên và chưa có bằng chứng timing. Không tự xác nhận hoặc tự xuất.
- Chuyên sâu: sau lượt ngữ cảnh tăng cường, chỉ thử PCM gốc cho đích chưa có câu hợp lệ, khi hai dạng sóng khác biệt đáng kể và còn ngân sách. Tối đa 4 lượt mới / 30 giây ngữ cảnh trong ngân sách hiện hữu; không thay thế câu đã phục hồi. Cache raw riêng, gồm kết quả rỗng; hủy/lỗi không ghi kết quả. Cache mới tham gia LRU hiện có. Giữ tiến trình dưới 100% đến khi hoàn tất.
- 89 kiểm thử chọn lọc đạt, 9 mới; dữ liệu tổng hợp và ASR giả lập. Chưa nghiệm thu GUI/PySide6, Windows/DPI, toàn bộ suite hoặc model/video thật. Ngưỡng khác biệt dạng sóng là heuristic, không phải nhận dạng tiếng nói. Không thêm model/phụ thuộc. Chưa tự chọn nhiều engine, chưa giải quyết tất cả vùng sát biên hoặc tồn đọng cache đa tiến trình. Không chứng minh tăng tốc/WER/CER thực tế.
- Chi tiết: docs/RC659_ADAPTIVE_RECOGNITION_STRATEGY_VI.md.

## Kiểm thử

........................................................................ [ 80%]
.................                                                        [100%]
89 passed in 2.17s

Dùng chế độ Chuyên sâu để bật đối chứng PCM gốc có điều kiện. Cân bằng và Nhanh không tăng số lượt suy luận.
