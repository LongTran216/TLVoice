# RC637 – Tái sử dụng căn chỉnh audio trong tác vụ

- Cả xem trước chính xác và xuất WAV sử dụng chung kết quả căn chỉnh khi nguồn PCM, tốc độ, sức chứa mẫu, giới hạn và sample rate trùng nhau. Chỉ giữ kết quả biến đổi riêng trong phiên render, không lưu cache mới xuyên dự án. Xác thực metadata nguồn, kết quả và FFmpeg trước khi tái sử dụng; không phải khóa nguyên tử. Không tái sử dụng kết quả còn vượt sức chứa.
- Áp dụng trước hiệu chỉnh động lực theo từng câu; không dùng lại audio đã xử lý ngữ điệu riêng. Không thay đổi chính sách tốc độ, timecode, giọng hay tùy chọn.
- Giảm đọc header nguồn lặp trong phục hồi chia vế; kiểm tra metadata nguồn trước khi chấp nhận ứng viên.
- Chỉ số `fit_task_reuses` đếm lượt bỏ qua đường dẫn fit, bao gồm tra cứu checkpoint nếu có.
- Hai câu giống nhau cùng sức chứa: 1 thay vì 2 lượt gọi đường dẫn fit; xuất bằng FFmpeg thật với nguồn sine tổng hợp, hai vùng PCM bằng nhau. Khác sức chứa: không tái sử dụng. Không phải benchmark tốc độ toàn pipeline.
- 189 kiểm thử hồi quy chọn lọc đạt trong 14,94 giây. Chưa chạy VieNeu/Whisper thật, GUI Windows 11, toàn bộ suite. Cache thử nghiệm và INT8 giữ nguyên. Không thêm thư viện/model.
