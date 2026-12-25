# RC238 – Adaptive Voice & Dubbing Intelligence

Nguồn: RC237 Advanced Recognition Intelligence. Version 18.0.6rc238. Không thêm dependency/model. Giữ các tối ưu RC236–237.

## Triển khai
- Lồng tiếng: chuẩn hóa WAV PCM16 mono đúng sample rate, tốc độ 1.0 bằng sao chép nguyên byte có kiểm tra nguồn, không gọi FFmpeg. Audio không tương thích vẫn dùng FFmpeg; ở tốc độ 1.0 bỏ atempo. Tất cả đường chuẩn hóa ghi file tạm cùng thư mục, hủy/lỗi giữ đầu ra cũ; kiểm tra chữ ký nguồn trước xuất bản. Không thay đổi tempo ngoài 1.0.
- Tái sử dụng audio trong cùng tác vụ ngay cả không có checkpoint: chỉ với nội dung, giọng, tốc độ và chữ ký mẫu giọng trùng chính xác. Chỉ tra cứu mẫu giọng cho nhóm có câu trùng; không ghi cache đĩa mới. Giữ quy trình kiểm chứng và khôi phục theo câu, checkpoint tương thích, fit cache và chống chồng tiếng hiện có. Không đổi nội dung văn bản hoặc timecode.
- Tận dụng số mẫu đã kiểm tra khi retry fit, giảm đọc metadata lặp lại.
- Dịch Gemini: thay đệ quy chia yêu cầu/nhận phản hồi thiếu dòng bằng stack công việc tuần tự, giữ thứ tự ngữ cảnh, ngân sách và cơ chế lưu checkpoint cũ. Không tự động dịch lại câu đã có kết quả trong checkpoint hiện hành.
- Version và tên Portable đồng nhất RC238.

## Kiểm thử
- Linux/Python 3.13.5, 408 tệp chia 21 nhóm. 2570 đạt, 0 thất bại, 0 lỗi, 7 bỏ qua. 6 test mới. Tất cả nhóm exit 0.
- Lượt đầu có hai lỗi do truy vấn thư viện giọng cho câu chỉ xuất hiện một lần; đã sửa, chạy lại toàn bộ. Xem `rc238_regression_initial/` và `rc238_regression/`.
- A/B riêng công đoạn chuẩn hóa: WAV tổng hợp mono PCM16 24kHz dài 3 giây, 9 lượt, median lệnh FFmpeg RC237 74.610 ms và đường PCM RC238 0.768 ms, hệ số 97.19x. Cả hai đầu ra 72000 mẫu; RC238 giống từng byte nguồn. Xem `rc238_pcm_ab.json`. Đây không phải benchmark suy luận VieNeu, không phải mức tăng tốc tổng pipeline.
- Test giả lập TTS: 3 cue trong đó 2 cue cùng nội dung/giọng, chỉ 2 lần synthesize, vị trí mẫu khớp. Test FFmpeg thật chuyển stereo sang mono giữ số mẫu ở 1x.

## Giới hạn nghiệm thu
- Chưa benchmark model thật Windows 11/CPU 16 GB, Qt hoặc EXE Portable; 7 skipped do môi trường. Chưa đo WER/CER TTS, chất lượng dịch, chất lượng giọng, độ tự nhiên hoặc hiệu năng toàn pipeline.
- Không thay model, thuật toán suy luận VieNeu, bộ lập kế hoạch thời lượng thích ứng hoặc thuật toán dịch ngữ nghĩa. Không triển khai bộ từ điển phát âm mới, dự đoán thời lượng theo mẫu giọng mới, cache embedding SDK mới hoặc thiết kế lại GUI. Các tính năng tương ứng hiện có vẫn giữ nguyên; không coi các mục đề xuất này đã hoàn thành mới trong RC238. Cache checkpoint cũ vẫn giữ namespace để tương thích; không chứng minh cache cũ được tạo bởi cùng model/normalizer. Có thể dùng chức năng tạo lại câu hoặc checkpoint mới khi muốn nhận audio theo chính sách mới.
- Câu trùng dùng cùng bản thu cơ sở khi không có checkpoint, do đó giảm biến thiên ngẫu nhiên giữa các lần lặp; các bước căn thời lượng vẫn độc lập. Không áp dụng tái sử dụng fuzzy.

## Kiểm tra máy đích
`VERIFY.bat`, `VERIFY_GUI.bat`, `VERIFY_DPI.bat`.
`VERIFY_PRODUCTION.bat --output reports\rc238_windows --tests --test-shard-size 20 --models --speech "D:\sample.wav"`
Benchmark PCM: `.venv\Scripts\python.exe scripts\benchmark_rc238_pcm.py --output reports\rc238_pcm_windows.json`
