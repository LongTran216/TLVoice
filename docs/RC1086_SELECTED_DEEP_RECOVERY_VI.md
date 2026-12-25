# RC1086 – Phục hồi vùng nghi thiếu chuyên sâu

**18.0.268rc1086, ứng viên mã nguồn.** Tiếp nối gói Multi Evidence CPU Review. Không tăng RC1087 do chưa nghiệm thu toàn bộ R01–R15 trên máy đích và corpus đa ngôn ngữ.

## Những vấn đề được xử lý trong lần này

- Cửa sổ Phục hồi lời thoại có nút **Chỉ chọn vùng nghi thiếu**: chọn toàn bộ nhãn “Nghi thiếu lời”, bỏ chọn “Sát biên · xem timecode”. Phân loại này là hình học và bằng chứng âm thanh, không khẳng định chắc chắn vùng có lời.
- Mặc định hội thoại dùng **Chuyên sâu** và **Xử lý hết vùng đã chọn theo từng nhóm**. Có thể chuyển sang Nhanh/Cân bằng hoặc tắt xử lý hết để giữ hành vi giới hạn một lượt. Ca nhạc giữ quy trình cũ vì không thể coi tín hiệu nhạc nền là lời nói.
- Thay vì cấp một ngân sách tổng cho hàng trăm vùng, chia nhóm tuần tự tối đa 8 vùng / 30 giây đích sau khi chia vùng dài 25 giây. Mỗi nhóm có giới hạn ASR / thời lượng real context, không lặp vô hạn. Dùng một PCM nguồn và một Whisper lease; checkpoint dùng chung và kiểm tra fingerprint. Đối chứng độc lập (nếu đã cấu hình) chạy sau các nhóm Whisper, chỉ chuyển engine một lần. Không bắt buộc cài thêm model.
- Với các nhóm mới, ưu tiên lượt ASR theo cụm không retry cụm nhân tạo, dành ngân sách cho real context, PCM nguyên gốc và các chiến lược âm học của engine hiện có. Giữ native word timing, chặn PCM zero, không chèn đè câu có nội dung, giữ nguyên câu khóa. Đề xuất phải duyệt; số vùng còn chưa phủ không phải số câu chắc chắn thiếu.
- Tiến độ theo nhóm; báo nhóm đã xử lý, số vùng đầu vào, số vùng còn chưa có đề xuất, chi phí ASR. Nếu dừng, không tự ghi đề xuất chưa duyệt; khi bật resume, các checkpoint hợp lệ có thể được tái sử dụng. Vùng không xử lý được vẫn hiện trong bản đồ lời nói và không được ghi là im lặng.
- Bỏ menu “Chỉ quét vùng nghi thiếu”. Quét chỉ là bước chuẩn bị khi bản đồ chưa đủ hoặc không hợp lệ; từ bản đồ hiện có chuyển thẳng sang lựa chọn vùng nhận dạng. Nút track cũng chuyển sang nhận dạng. Kiểm chứng toàn nguồn dẫn đến lựa chọn phục hồi, không chỉ kết thúc sau quét. Chờ worker hoàn tất trước khi mở lựa chọn hoặc duyệt nhóm.
- Thanh trạng thái Sẵn sàng/Đang xử lý/Cần duyệt/Hoàn thành giữ chiều cao dựa trên size hint của chữ, nút điều hướng, status. Khi thu nhỏ, tên thương hiệu rút gọn; workspace co thay vì làm biến mất header.
- Đối chiếu lời thoại: hiển thị ngay lý do không thể kiểm chứng, ví dụ ngôn ngữ Auto, và không đưa câu khóa/karaoke trong nhóm đã chọn sang kiểm chứng. Câu bảo vệ vẫn nghe được.

## Kết quả CPU thật (Linux, Python 3.11.18)

Mẫu thoại tiếng Anh 12 giây có 3 câu tham chiếu, lặp 20 lần thành 240 giây, 60 vùng đã đánh dấu. Faster-Whisper Tiny int8, 4 threads, beam 3, không checkpoint, không verifier độc lập. Một lần chạy mỗi phương án. So sánh tuyến cũ của chính RC1086 và tuyến mới, không phải benchmark đầu-cuối RC1085. CER/WER tính từ văn bản đề xuất trong từng vùng, bỏ dấu câu và phân biệt hoa thường; chưa áp dụng đề xuất.

| Chỉ số | Một ngân sách cũ | Chia hết vùng mới |
|---|---:|---:|
| Vùng có đề xuất | 18/60 | 52/60 |
| Vùng đúng nguyên văn | 12/60 | 36/60 |
| CER | 72,86% | 18,57% |
| WER | 72,50% | 18,33% |
| Khoảng đích còn chưa phủ (bao gồm đệm) | 129,16s | 87,40s |
| Lượt giải mã mới | 12 | 57 |
| Giây âm thanh giải mã (gồm ngữ cảnh) | 179,00 | 499,98 |
| Thời gian thực thi | 6,86s | 21,39s |
| RSS đỉnh tiến trình | 252,45 MiB | 268,66 MiB |

Cải thiện phạm vi xử lý và lỗi chữ trên mẫu cố ý lặp; tổng thời gian tăng 3,12 lần, không phải tăng tốc toàn tác vụ. Số lượt đọc model và PCM được kiểm tra bằng mô phỏng worker. Không suy rộng chất lượng này sang phim 58 phút, tiếng Trung, tiếng Việt hoặc Medium/Large. Không xác nhận 8 vùng còn lại là im lặng. Số khoảng còn chưa phủ có thể tăng khi một khoảng được chia nhỏ bởi cue mới; thời lượng còn lại hữu ích hơn đếm khoảng.

## Kiểm tra giao diện

Qt offscreen, năm scale 1/1.25/1.5/1.75/2; mỗi scale kiểm tra 11 trạng thái ở bốn kích thước 1480×840, 1050×700, 900×600 và 760×540. Tổng 220 tổ hợp; kiểm tra badge nằm trong header/window, đủ size hint và visible; dialog 599 dòng chọn 299 vùng isolated, nút nằm trong khung. Không tương đương màn hình Windows thật.

## Dùng trên Windows

Giải nén thư mục mới, giữ dữ liệu dự án, .venv và model cũ. INSTALL.bat nếu cần cài phụ thuộc phù hợp với thư mục mới; START_VNVOICE.vbs khởi động không console. Không dùng uv sync trần. Với phim tiếng Trung: chọn ngôn ngữ zh, model Whisper đã cài (Small hoặc Medium tùy máy), nhận dạng nguyên ngữ, sau đó Biên tập > Phục hồi lời thoại > Nhận dạng vùng nghi thiếu. Bấm Chỉ chọn vùng nghi thiếu, chọn Chuyên sâu và bật xử lý hết, duyệt đề xuất. Xem lại vùng sát biên/timecode và câu có ít chữ bằng Hoàn thiện phụ đề / Đối chiếu lời thoại.

Lệnh thử CPU với model Tiny tại chỗ:
```bat
.venv\Scripts\python.exe scripts\benchmark_rc1086_selected.py --model models\whisper\tiny --route legacy --output legacy.json
.venv\Scripts\python.exe scripts\benchmark_rc1086_selected.py --model models\whisper\tiny --route selected --output selected.json
```
Cần PYTHONPATH=src nếu chưa cài package. Báo cáo đầy đủ ở reports/rc1086_selected; các báo cáo trong rc1086_review thuộc bản trước. Không có model, runtime, wheelhouse hoặc EXE trong ZIP. Chưa nghiệm thu Windows 11, offline portable, video thực đa ngôn ngữ, RAM 16GB, Medium/Large, Sherpa. 

## Trạng thái nghiệm thu thực tế

- Hồi quy tập trung: 2.098 test đạt, 33 subtest đạt (regression_final.log).
- Kiểm thử lại hợp đồng UI/worker sau khi cập nhật các kỳ vọng cũ: 42 test đạt (regression_updated_contracts.log), bao gồm các test mới, chọn/hủy, chuyển worker và hành vi một ngân sách. Các số đếm có giao nhau, không cộng.
- Kiểm thử rộng trước khi cập nhật các test hợp đồng cũ: 9.544 đạt, 48 lỗi, 2 bỏ qua, 33 subtest đạt (regression.log). Bốn lỗi do thay đổi menu, mặc định deep và thời điểm chuyển callback; một lỗi do mock thiếu phương thức duration có từ baseline. Các test này đã chạy lại đạt. Những lỗi khác chưa được phân loại đầy đủ: có test giả định UI đời cũ, test socket loopback không chạy được do guard offline và các vấn đề khác. Không suy diễn các lỗi còn lại đều do môi trường hoặc đều có từ baseline. Chưa chạy lại toàn bộ suite sau chỉnh fixture.
- Đã phân tích cú pháp 2.015 file Python, không lỗi. Kiểm tra Qt đã chạy lại sau chỉnh header/theme.
- Lệnh kiểm tra tái lập: VERIFY_RC1086_SELECTED.bat (cần pytest và các phụ thuộc ứng dụng trong .venv; không tải model). Batch này chưa chạy trực tiếp trên Windows; các lệnh Python tương ứng đã chạy trên Linux.
- R14 có dữ liệu CPU thực phạm vi hẹp, R15 chưa đạt vì full suite còn lỗi và chưa nghiệm thu Windows. Không đổi tên phiên bản sang RC1087, không đánh dấu phát hành ổn định.
