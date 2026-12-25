# Nghiệm thu RC52

RC52 phát triển trực tiếp từ gói mã nguồn RC51. Kiểm tra trên Linux với PySide6 6.8.3 và FFmpeg 7.1.5.

| Phép thử | Kết quả |
| --- | --- |
| Bảng căn chỉnh | Hiển thị tất cả đề xuất của lượt xử lý, nội dung, khoảng thời gian cũ và mới, độ lệch đầu và cuối. Bằng chứng hiện tại là nội dung ASR khớp sau chuẩn hóa. |
| Chọn và hoàn tác trong cửa sổ chính | Áp dụng dòng 1 và 3 trên ba câu mẫu. Dòng 2 giữ nguyên. Undo phục hồi cả nhóm. Redo áp dụng lại đúng hai câu. |
| Nghe một khoảng nguồn | Qt phát theo đồng hồ media và tự dừng tại 960 ms với câu 1 có khoảng 500–960 ms. Môi trường Linux không có thiết bị âm thanh để kiểm tra bằng tai. |
| Đối chiếu RC51 và RC52 | Dùng cùng bảng mốc tham chiếu làm đầu vào cho thuật toán đối chiếu. Cả hai tạo đủ ba đề xuất cho SRT trễ 250 ms. Sau áp dụng toàn bộ, sai lệch so với tham chiếu bằng 0 ms. Phép thử đo logic căn và áp dụng khi đã có mốc tham chiếu. |
| Xuất video gốc không tiếng | Hai bản đều xuất MP4 dài 12 giây với một track tiếng. Tương quan dạng sóng với WAV gốc trên từng câu lớn hơn 0,95. Ngoài các khoảng có thoại và biên dung sai AAC 64 ms, biên độ đo được bằng 0. |
| Giao diện toàn ứng dụng | Kiểm tra workspace Qt offscreen đạt. |

Bộ mẫu trong `tests/media/rc52` gồm video có thoại, video không tiếng, WAV, SRT chuẩn và SRT trễ 250 ms. Ba câu tiếng Anh được tạo bằng hai giọng FLite, tăng tốc 1,35 lần và bố trí ở đầu, giữa đoạn thoại và sau khoảng im lặng dài. Mốc tham chiếu được tính từ biên độ PCM khi ghép mẫu.

Độ chính xác của Whisper trên hội thoại thật, chất lượng giọng VieNeu, phát âm thanh trên Windows 11 và gói Portable Offline còn cần nghiệm thu trên máy đích. RC52 giữ thuật toán đối chiếu của RC51 và cung cấp bước duyệt có chọn lọc trước khi thay đổi dự án.

Toàn bộ pytest đạt 1.006/1.006 ca. Cú pháp mã nguồn đã kiểm tra theo Python 3.11.
