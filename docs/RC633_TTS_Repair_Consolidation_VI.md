# RC633 – TTS Repair Consolidation

Dùng chung chính sách chấp nhận phục hồi cho Lồng tiếng và Tạo giọng dài; kiểm tra dấu vết audio trước khi tạo ứng viên và trước ASR lần hai, không kiểm chứng ứng viên có nguồn đã thay đổi. Giữ kiểm tra tại thời điểm chấp nhận. Lồng tiếng dùng tên ứng viên riêng biệt, dọn raw và ứng viên không được chấp nhận, dọn cả khi hủy hoặc báo cáo lỗi; giữ ứng viên được chọn và audio gốc. Báo cáo Tạo giọng cũ thiếu trường observed vẫn tương thích, giá trị sai kiểu bị từ chối. Giữ giới hạn 20 lượt TTS, RC632 ghép khoảng đệm và ngưỡng chất lượng hiện tại. Không bổ sung model, tùy chọn hay phụ thuộc.

Hồi quy chọn lọc: 379 đạt (18,55 giây), gồm 7 ca mới. Hai ca đối chứng xác nhận bỏ một lượt ASR khi nguồn thay đổi trong lúc tạo ứng viên. Ba lỗi hồi quy tương thích báo cáo cũ trong lần chạy đầu đã được sửa. Chưa nghiệm thu VieNeu/Whisper thật, GUI Windows 11, toàn bộ test hoặc tốc độ dự án thực tế. Kiểm tra metadata không phải khóa file nguyên tử; vẫn có khả năng thay đổi giữa các lần kiểm tra. Cache thử nghiệm và INT8 giữ nguyên. Không thay đổi thuật toán phát âm hay suy luận model. Xem reports/rc633_selected_tests.log.

