# VNVoice Studio 18.0.6rc51 — Rà soát quy trình và nghiệm thu

Bản gốc là RC50 do người dùng cung cấp. RC51 ưu tiên luồng tạo phụ đề, phân vai, lồng tiếng, xóa phụ đề và xuất video trên Windows 11 CPU-only, RAM 16 GB. Các phần chỉnh sửa sử dụng engine và cơ chế đóng gói hiện có.

## Rà soát các khu vực làm việc

| Khu vực | Luồng đang có trong mã nguồn | RC51 và tiêu chí còn mở |
| --- | --- | --- |
| Tạo giọng | Nhập văn bản → chia đoạn → VieNeu → WAV và trình nghe thử | Kiểm thử hồi quy bộ chia, đầu ra và cache. Cần đo phát âm, độ tự nhiên và RAM đỉnh trên máy đích. |
| Clone & Thư viện | Kiểm tra mẫu thu → nghe thử → lưu giọng → dùng lại trong TTS và phân vai | Giữ quy trình hiện có. Nghiệm thu với mẫu thu sạch, mẫu nhiễu và so sánh qua nhiều câu thoại. |
| Sách & Tài liệu | Nhập PDF, EPUB, DOCX hoặc văn bản → OCR khi cần → chia chương → tổng hợp và xuất | Kiểm thử hồi quy luồng audiobook và checkpoint. Cần một bộ tài liệu thực tế có PDF ảnh và chương dài trên Windows. |
| Đạo diễn truyện | Phân đoạn thoại → nhân vật → gán giọng → nghe hoặc xuất | Giữ luồng hội thoại và đạo diễn hợp nhất. Cần đo lỗi phân vai và độ liền mạch ở đoạn nhiều người nói. |
| Studio âm thanh | Tạo nhạc, biên tập, phối âm và thư viện trên một trang với nhóm thu gọn | Chạy hồi quy thời lượng, chia đoạn, checkpoint và xử lý tệp. Tạo nhạc AI là hạng mục phụ. Chưa nghiệm thu ACE-Step dài trên CPU hoặc luồng chỉnh nhạc nhiều track. |
| Video & Lồng tiếng | Nguồn → phụ đề và timeline → căn thời gian → thuyết minh → nghe trước → trộn và xuất | Trộn thường hỗ trợ video gốc không tiếng, giữ thuyết minh khi tiếng gốc kết thúc sớm trong chế độ giới hạn theo video. Mixer Pro kiểm tra cả video, thuyết minh và nhạc nền trước khi công bố. Dòng trạng thái xuống hàng để dành chỗ cho nút xuất. Kiểm tra thủ công kéo thả, phóng to timeline, tua, toàn màn hình và độ lệch tiếng trên Windows vẫn cần thực hiện. |
| Xóa phụ đề gốc | Xác định luồng mềm hoặc vùng chữ cứng → xem thử FFmpeg → vùng cố định hoặc lịch nhiều vùng → xuất | Kiểm tra nguồn khi bắt đầu và trước khi ghi file. Hủy khi thử preset hay đang xuất được báo đúng trạng thái. Đề xuất vùng Tesseract chỉ áp dụng khi nguồn, vùng tìm và lịch vẫn khớp. Cần đánh giá vệt mờ và chất lượng phục hồi trên video dọc, nền động và nhiều vùng. |
| Nhận dạng & Dịch | Trích luồng phụ đề mềm hoặc ASR offline → kiểm tra mốc → phân vai → dịch Gemini hoặc HY-MT nếu đã thiết lập | ASR và trích phụ đề mềm bảo vệ các chỉnh sửa trong lúc chờ. Kết quả phân vai và bản dịch bị loại nếu nguồn đổi, kể cả khi thay file tại cùng đường dẫn. Cần đo CER/WER, sai lệch timecode, DER và chất lượng dịch trên tập tham chiếu. |
| Cài đặt | Chủ đề, gradient, thư mục, runtime, model và launcher Windows | Giữ cấu hình hiện có. Đã chạy kiểm tra hình học Qt trên Linux. Cần nghiệm thu khả năng mở cửa sổ, font, DPI, audio device và đăng ký runtime trên Windows. |
| Tác vụ & Dự án | Hàng đợi phiên làm việc, lịch sử, batch video và checkpoint của từng engine | Màn hình Tác vụ đồng bộ tiến độ xác định hoặc chưa xác định, hiển thị yêu cầu dừng và có nút dừng tại chỗ. Truy vấn lịch sử chỉ chạy khi bảng hiện. Hàng đợi GUI thông thường sống trong phiên. Từng engine và batch có cơ chế tiếp tục riêng, cần kiểm tra ép thoát/khởi động lại trên Windows. |

## Hành vi quan trọng

- Sau khi bắt đầu nhận dạng hoặc trích phụ đề mềm, nếu người dùng sửa bảng phụ đề thì kết quả cũ sẽ không thay bảng. Luồng phụ đề rỗng cũng không thay bảng.
- Xác thực nguồn theo đường dẫn chuẩn, định danh hệ thống tệp, kích thước và thời gian sửa. Quy tắc này dùng cho kết quả phân vai nhiều giai đoạn, dịch có video nguồn, tìm vùng chữ và xuất video.
- Checkpoint tìm vùng chữ dùng khóa mới để phân biệt file được thay tại cùng đường dẫn. Các lượt quét dở từ RC50 thuộc định dạng khóa cũ và cần chạy lại. Các file checkpoint cũ vẫn nằm trên đĩa.
- Mixer Pro và xóa phụ đề tiếp tục xuất qua file tạm. Nếu nguồn thay đổi trong lúc xử lý hoặc hủy trước khi công bố, file đích cũ được bảo toàn.

## Nghiệm thu

Xem `TEST_RESULTS_RC51.txt` để biết kết quả kiểm thử và cấu hình chạy. Bản này là ZIP mã nguồn cho Windows. Các hạng mục còn mở gồm cài đặt sạch trên Windows 11, tương thích FFmpeg 9.1, phát video và âm thanh với thiết bị thật, đo chất lượng model, giới hạn tài nguyên 16 GB và xây dựng rồi thử bản Portable Offline trên máy sạch. Danh sách yêu cầu và lịch sử đầy đủ vẫn nằm trong `../docs/BACKLOG.md`, `../docs/REQUIREMENTS_MATRIX.md` và `../CHANGELOG.md`.

### Thứ tự kiểm tra trên máy đích

1. Giải nén vào thư mục song song với RC50. Chạy `INSTALL.bat` và `VERIFY.bat`. Dùng `START_VNVOICE.vbs` để mở ứng dụng không có cửa sổ console.
2. Mở một video có phụ đề mềm và một video cần nhận dạng. Sửa một câu khi tác vụ đang xử lý để xác nhận kết quả cũ bị bỏ. Thử một dự án có nhiều người nói và kiểm tra nhãn chưa rõ trước khi gán giọng.
3. Tạo thuyết minh từ phụ đề. Thử xuất MP4 ở chế độ trộn thường và Mixer Pro với một nguồn không tiếng và một nguồn tiếng gốc ngắn hơn video. So sánh phần cuối lời thoại, timecode và thời lượng đầu ra.
4. Với video chữ cứng, chọn vùng, dùng xem trước, rồi thử lịch nhiều vùng. Dừng một lượt mã hóa và kiểm tra file kết quả có sẵn.
5. Chạy `VERIFY_DPI.bat`, sau đó dùng `BUILD_PORTABLE.bat` nếu cần kiểm tra gói offline trên máy Windows sạch.
