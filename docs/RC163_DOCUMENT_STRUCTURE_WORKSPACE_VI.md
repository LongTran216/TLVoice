# RC163 – Professional Video Workspace & Document Structure Intelligence

## Tài liệu (D2)
- DOCX: đọc đoạn và bảng theo thứ tự XML, kể cả bảng lồng nhau; ô gộp chỉ đọc một lần. Heading 1 là ranh giới chương; Heading 2 trở xuống vẫn là nội dung nếu không khớp quy tắc tiêu đề chương. Không thêm ký tự tiêu đề vào văn bản.
- EPUB: ưu tiên spine, loại tài liệu điều hướng EpubNav, thêm các tài liệu nội dung không có trong spine theo thứ tự danh mục. Giữ đoạn, h1, ô bảng và văn bản inline. Không phải bộ phân tích bố cục EPUB hoàn chỉnh.
- TXT/PDF: nhận diện chương tiếng Trung, số Ả Rập và La Mã; giữ nguyên nội dung và khoảng cách đoạn khi chia chương. PDF vẫn dùng OCR chọn lọc RC162; chưa phân tích bố cục nhiều cột, header/footer, chú thích, bảng ảnh.
- Bộ đọc DOCX/EPUB dùng chung giữa trích văn bản và kế hoạch audiobook; xem trước dùng cùng bộ chia chương. Thay đổi cách chia chương có thể khiến chương/đoạn cũ không còn khớp checksum; không dùng lại audio sai nội dung. Không xóa checkpoint cũ. Không tự bỏ nội dung văn bản thường.

## Video Workspace
- Cache LRU 128 thumbnail chi tiết, khóa theo đường dẫn, timestamp nguồn và timestamp khung. Không cache seek rỗng. Cache viewport và cache đĩa cũ giữ nguyên.
- Khi vùng detail chưa bao phủ tile, hiển thị thumbnail overview gần nhất (chỉ là hình đại diện, không phải frame chính xác); khi detail có dữ liệu, ưu tiên detail.
- Hủy tác vụ vẫn dùng cơ chế RC162. Không thêm dependency. Không thay đổi dữ liệu timeline, encoder hoặc video đầu ra.

## Kiểm thử và giới hạn
- 92 test chọn lọc, trong đó 5 test mới; DOCX thật, FFmpeg thật, EPUB mô phỏng. Hai viewport 0–4s và 1–5s, 4 thumbnail mỗi vùng: 5 lượt seek thay vì 8, giảm 37,5% số lượt seek mẫu. Không suy ra tăng tốc toàn hệ thống từ con số này.
- Chưa cài EbookLib/PySide6, chưa nghiệm thu GUI Windows, VieNeu/Sherpa thật, Portable hoặc toàn bộ suite. Không cam kết tốc độ hay giảm RAM thực tế. Chưa thực hiện proxy editing, tái cấu trúc timeline toàn diện, đa cột PDF hay chuẩn hóa cách đọc. Các phần này vẫn là tồn đọng.

## Lộ trình tiếp theo
RC164 – Unified Production Studio: D3 Semantic Narration (phân đoạn, chuẩn hóa đọc có kiểm soát), quản lý dự án Tài liệu, chọn phạm vi/chương, thống nhất tiến trình và cache, tiếp tục proxy/waveform/preview và bảo vệ tài nguyên. Không bắt buộc thêm model. D4–D6, visual restoration, Worker Isolation cho các tác vụ khác và hợp nhất timecode vẫn tiếp tục.
