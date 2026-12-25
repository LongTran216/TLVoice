# RC162 – Document Production & Memory Intelligence

## Phạm vi

Nâng cấp từ RC161. Sách & Tài liệu là phân hệ sản xuất chính, không chỉ là ô nhập văn bản TTS. Giữ nguyên Windows 11/CPU-only/RAM 16 GB, VieNeu-TTS ONNX, các engine hiện có, không cài thêm dependency bắt buộc.

## Kiểm tra RC161 trước khi thay đổi

| Khâu | Mã nguồn | Phát hiện |
|---|---|---|
| Nhập tài liệu | text_tools.py, book_jobs.py | PDF chỉ trích lớp chữ trong luồng xuất theo chương; trang scan có thể mất nội dung. DOCX tách chương dựa vào heading; EPUB theo thứ tự item, chưa có đảm bảo spine đầy đủ. |
| OCR PDF | ocr_tools.py, main.py | OCR toàn PDF đưa vào ô preview, nhưng export_chapters đọc lại file gốc, không dùng văn bản OCR đã sửa. |
| Preview | book_jobs.py | Tiêu đề có thể lặp; nhãn đủ/thiếu nội dung chưa phân biệt chắc chắn với PDF scan. |
| Kế hoạch | book_jobs.py, text_tools.py | Số đoạn 500–900 ký tự; token liền rất dài có thể vượt giới hạn; tiến độ chỉ theo chương. |
| TTS | engine.py, pipeline.py, tts_memory.py | Model được tái sử dụng trong ứng dụng; giải phóng tham chiếu không chắc thu hồi toàn bộ native memory. |
| Checkpoint | book_jobs.py, pipeline.py | Tái sử dụng WAV đoạn nhưng ghi lại manifest lớn, không bỏ qua bước ghép chương đã hoàn thành. |
| Ghép/xuất | pipeline.py, audio_tools.py | Tạo combined.wav trung gian trước khi sao chép hoặc encode MP3. |
| Xóa phụ đề | subtitle_removal.py, smart_video_encoder.py | Chế độ tự động thăm dò metadata nguồn nhiều lần; encoder lại thăm dò nguồn. |

## Quy trình RC162

1. Mở tài liệu: đọc mục lục, bản xem trước có giới hạn; cảnh báo trang PDF thiếu văn bản.
2. PDF: nếu bật OCR tự động, chỉ nhận dạng trang không có lớp chữ; chọn ngôn ngữ OCR; lưu trang thành công theo định danh nguồn và ngôn ngữ. Nếu vẫn còn trang không có chữ, dừng để người dùng xác minh, không tự bỏ trang. Điều này cũng có thể chặn PDF chứa trang trắng hoặc ảnh minh họa có chủ ý. OCR toàn trang có thể xuất TXT để kiểm tra thủ công.
3. Lập kế hoạch chương và tổng số đoạn; lưu nội dung chương trên đĩa trong thư mục tạm để không giữ đồng thời toàn bộ kế hoạch dưới dạng các chuỗi chương. PDF và EPUB vẫn cần trích nội dung trong RAM ở một số bước, chưa phải parser streaming đầy đủ.
4. Xuất audiobook: ưu tiên worker độc lập, một tiến trình cho toàn bộ cuốn, không khởi động lại model sau từng câu. Chạy trong tiến trình riêng khi chọn tick; phiên bản frozen chưa hỗ trợ chế độ này và tick sẽ bị vô hiệu hóa.
5. Dùng lại chương đã hoàn thành nếu hash nội dung, hash audio và thời lượng hợp lệ. Nếu file chương bị hỏng thì ghép lại từ checkpoint đoạn nếu có; nếu đoạn hỏng thì tái tổng hợp riêng đoạn đó.
6. Bảo vệ RAM RC161 vẫn áp dụng trong worker; nếu RAM quá thấp thì tạm dừng, giữ checkpoint. Không tự động lặp nạp model khi thiếu RAM. Hủy thông thường yêu cầu worker dừng; nếu không dừng trong 15 giây, tiến trình riêng và tiến trình con của nó có thể bị kết thúc để tránh giữ RAM. Đoạn đang tạo dở có thể mất; đoạn đã commit được giữ.
7. Ghép trực tiếp vào định dạng WAV/MP3, kiểm tra đầu ra, cập nhật manifest và phát hành file atomically. Không tự xóa file audio trung gian checkpoint hoặc dự án cũ.
8. Kết thúc worker: hệ điều hành thu hồi bộ nhớ tiến trình đó. RSS của GUI và tiến trình con được hiển thị riêng trong trung tâm tác vụ. RSS cộng dồn có thể chứa trang nhớ chia sẻ, không đồng nghĩa RAM vật lý độc quyền. Log worker trong thư mục logs/book-worker-*.json ghi RAM đỉnh lấy mẫu và thời gian, không lưu nội dung tài liệu.

## Sử dụng

Tab Sách & Tài liệu:
- Mở tài liệu; kiểm tra thống kê và mục lục. Ô xem trước không đại diện toàn bộ sách nếu nội dung bị giới hạn.
- PDF: chọn đúng ngôn ngữ và tick tự OCR trang thiếu văn bản. Với tài liệu scan, cần Tesseract và Poppler đã cài bằng công cụ hiện có. Trang hỗn hợp chữ + ảnh trong cùng một trang chưa được phân tích theo vùng ảnh.
- Nếu cần OCR toàn PDF, dùng OCR PDF → TXT, kiểm tra/chỉnh sửa TXT và mở file đó để đọc. Văn bản OCR được lưu đầy đủ xuống đĩa, không đưa toàn bộ vào editor.
- Chọn giọng, định dạng, kích thước đoạn và thư mục audiobook. Tick tách tiến trình audiobook để cô lập model khi chạy từ Python.
- Xuất tài liệu gốc theo chương đọc file đã chọn. Tạo WAV từ nội dung đang hiển thị chỉ đọc ô văn bản, không đọc toàn bộ file; xác nhận nếu chỉ là preview. Thay đổi trong editor không sửa file nguồn.
- Nếu tạm dừng, chạy lại cùng nguồn, giọng, kích thước đoạn, định dạng và thư mục. Đổi tùy chọn PDF OCR/ngôn ngữ hoặc mẫu giọng có thể tạo thư mục mới; checkpoint RC161 vẫn có thể được tái sử dụng khi khóa đoạn khớp. Chương RC161 chưa có hash audio nên cần xác minh lại bằng luồng ghép từ checkpoint.
- Kiểm tra audiobook.json trong thư mục đầu ra: trạng thái, số chương, tổng số đoạn, chương tái sử dụng. Kiểm tra báo cáo logs và file audio thực tế.

## Xóa phụ đề

Tái sử dụng một lượt metadata nguồn giữa tự chọn soft/hard, cấu hình encoder và lệnh xuất. Bổ sung metadata pixel format, bit depth theo pixel format, bitrate, màu và xoay từ ffprobe để tránh lần inspect riêng trong encoder. Vẫn kiểm tra nguồn thay đổi, kiểm tra đầu ra, và giữ thuật toán FFmpeg hiện tại. Đây là tối ưu bước chuẩn bị, không phải thuật toán phục hồi hình ảnh mới hoặc tuyên bố tăng tốc toàn video.

## Lộ trình ưu tiên phân hệ Tài liệu

- D1 (RC162, nền tảng): lập kế hoạch, PDF hỗn hợp, checkpoint, worker riêng, xuất audio trực tiếp, tiến độ toàn cuốn.
- D2: Document Structure Intelligence. Parser theo thứ tự đọc EPUB/spine, DOCX heading/style, PDF layout đa cột và OCR theo vùng; nhận diện chương/phần/trang; đánh giá tỉ lệ nội dung đọc đủ và OCR CER bằng bộ mẫu đại diện.
- D3: Semantic Narration. Chia theo câu/đoạn/đối thoại, giới hạn linh hoạt dựa độ dài và RAM, xử lý số/ngày/đơn vị/viết tắt, xem trước kế hoạch; giữ văn bản gốc riêng với văn bản đọc đã chuẩn hóa.
- D4: Audiobook Production Workspace. Danh sách chương có trạng thái, chọn chương/phạm vi đọc, preview theo đoạn, sửa và tạo lại riêng đoạn, quản lý một giọng/nhiều giọng, tạm dừng/tiếp tục trực tiếp, mở thư mục và nghe thử. Tích hợp Đạo diễn truyện có xác nhận, không suy đoán vai tùy tiện.
- D5: Narration Quality & Timing. Đo khoảng lặng, clipping, loudness, độ dài bất thường, nhận dạng thiếu/lặp có chọn lọc; đồng bộ SRT/LRC từ audio thực; ghép chương/toàn sách và metadata audiobook. Không kiểm chứng toàn bộ bằng Whisper mặc định vì chi phí CPU.
- D6: Memory & Throughput Acceptance. Benchmark tài liệu ngắn/dài, DOCX 91 đoạn, PDF scan, clone voice trên máy Windows 11 16 GB; đo RTF, RSS GUI/worker, RAM khả dụng thấp nhất, số lần tải model, cache hit, thời gian ghép, khả năng hủy/resume và dữ liệu bị mất. Dựa trên kết quả mới chọn ngưỡng tái khởi tạo worker, CPU threads ONNX và dự đoán thời lượng. Không suy ra tiết kiệm RAM hoặc tốc độ thực tế khi chưa chạy model thật.

## Tồn đọng

RC162 chưa hoàn thiện toàn bộ parser tài liệu, chỉnh sửa theo chương, semantic chunking, phân vai truyện tự động, xuất một file audiobook toàn cuốn và subtitle đồng bộ, chưa có tái khởi tạo worker giữa chương hoặc tự động resume khi RAM trở lại. Tách worker chỉ áp dụng audiobook theo chương, không phải toàn bộ TTS. Chưa nghiệm thu native ONNX, VieNeu-TTS, GUI Windows 11 và portable frozen. Các cải tiến phục hồi hình ảnh nâng cao, speaker clustering, Unified Evidence Cache, Worker Isolation toàn hệ thống và các tồn đọng từ RC154–RC161 vẫn phải tiếp tục. Xem báo cáo RC162 để biết các kiểm thử đã thực hiện.
