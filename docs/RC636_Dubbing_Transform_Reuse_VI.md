# RC636 – Dubbing Transform Reuse

Tái sử dụng trong phạm vi một lần lồng tiếng kết quả cắt đệm zero và nén khoảng lặng zero khi cùng nguồn PCM, dấu vân tay metadata và tham số. Không dùng chung giữa các ngân sách nén khác nhau. Kiểm tra hủy, nguồn và đầu ra trước tái sử dụng. Báo cáo thêm padding_reuses, pause_reuses. Không thay đổi engine, không thêm tùy chọn, không bật cache thử nghiệm.

Hai kiểm thử tích hợp dùng PCM tổng hợp và TTS giả lập: cùng câu và khung thời lượng dùng lại cả hai phép xử lý; khác khung thời lượng không dùng lại kết quả nén. Hồi quy chọn lọc 234 đạt. Chưa đo thời gian VieNeu thật, chưa kiểm thử GUI Windows hoặc toàn bộ hệ thống. Metadata không phải khóa nguyên tử; không cam kết chống sửa file đồng thời.
