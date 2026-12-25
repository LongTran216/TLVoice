# RC56 – Unified Workflow & Reliability

## Rà soát mã RC55 và phạm vi RC56

| Nhóm | Luồng hiện có | Nhận xét và thay đổi RC56 |
|---|---|---|
| TTS/clone/sách | service, pipeline, book_jobs, voice_storage | Giữ nguyên tạo giọng, kiểm tra mẫu, checkpoint từng đoạn và xuất audio. Kiểm thử hồi quy pipeline; chưa đo VieNeu thực tế. |
| ASR | subtitle_ai, asr_checkpoint, precision_asr | Batch truyền checkpoint ASR và tiến độ engine; không thay model mặc định hoặc thuật toán. |
| Dịch | local_translation, subtitle_ai | Batch chuyển đường Argos cũ sang HY-MT cùng giao diện; kiểm tra runtime, checkpoint từng đoạn, hủy hợp tác. Tách khóa sản xuất có dịch để không tái dùng bản dịch Argos. |
| Phân vai | speaker_diarization, speaker_review | Giữ Sherpa và duyệt vai RC54; batch chuyển tiếp tiến trình phân vai. Chưa có bộ mẫu đánh giá độ chính xác mới. |
| OCR/xóa phụ đề | video_ocr, subtitle_removal, balanced_subtitle_removal | Giữ chế độ Cân bằng không OCR/OpenCV và Pro tùy chọn hiện có; truyền tiến độ khi batch xóa. Không thay thuật toán. |
| Lồng tiếng | subtitle_dubbing | Giữ kiểm tra thời lượng, cache câu, ghép theo timecode; chuyển tiến độ engine vào batch. |
| Xuất video | video_tools, autonomous | Giới hạn đầu ra theo thời lượng nguồn, báo tiến độ FFmpeg, kiểm tra nguồn trước khi công nhận checkpoint. |
| Batch | batch_production | Kiểm tra dấu nhận dạng nguồn, SRT, cấu hình, mẫu giọng đã đăng ký và đầu ra; hiển thị lỗi theo video; trạng thái hủy/lỗi không báo hoàn thành GUI. |
| Studio âm thanh/nhạc | music_runtime, music_long | Giữ nguyên, chạy một số kiểm thử hồi quy. |
| Giao diện | main, user_guide, batch_view | Bố trí nút batch 2 cột, giảm chiều cao tối thiểu bảng, tránh tái tạo bảng lịch sử khi dữ liệu không đổi. Hộp xem batch chỉ đọc, cập nhật hướng dẫn tiếng Việt. Giữ hệ theme/gradient cũ. |
| Tài nguyên | resource_runtime | Đọc đĩa theo thư mục xuất mặc định người dùng cấu hình, cảnh báo RAM dưới 4/2 GiB và đĩa dưới 2 GiB. Đây là ngưỡng tư vấn, không dự báo dung lượng cần cho từng tác vụ. |

## Khôi phục
- Batch phiên bản schema 1 cũ vẫn mở được; job cũ thiếu dấu nhận dạng được đưa qua pipeline để kiểm tra lại checkpoint, không mặc định bỏ qua. Không xóa file cũ.
- Dấu nhận dạng là đường dẫn, kích thước và mtime, không phải hash toàn bộ media. Cấu hình được hash SHA-256. Không đảm bảo phát hiện sửa nội dung nếu kích thước và mtime được cố tình giữ nguyên. Chưa giám sát mọi thay đổi trọng số model.
- Tiến độ tổng theo trọng số quy ước bằng nhau giữa các bước; tỷ lệ nội bộ lấy callback engine, ASR/dịch chia 65/35 nếu cả hai chạy. Không phải ETA và có thể lùi nếu engine thử lại.
- Cảnh báo đĩa chỉ áp dụng thư mục xuất mặc định, không phải mọi ổ đĩa của workspace batch.

## Nghiệm thu
94 kiểm thử chọn lọc đạt, 4 bỏ qua do thiếu PySide6. FFmpeg/ffprobe thực tế chạy video tổng hợp và kiểm tra khôi phục; kiểm thử HY-MT dùng engine giả lập, không đo chất lượng dịch thực. Python 3.13 Linux cho kiểm thử logic, không thay yêu cầu Python 3.11 Windows. Chưa chạy bộ test toàn bộ, Windows DPI/theme/Qt thực, AI inference, benchmark CPU/RAM hay đóng gói Portable Offline. Xem TEST_RESULTS_RC56.txt. Không tuyên bố các tính năng/độ chính xác được cải thiện nếu chưa đo.
