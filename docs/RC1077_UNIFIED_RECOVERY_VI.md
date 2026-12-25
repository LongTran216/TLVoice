# RC1077 — Unified Recognition & Recovery Controller (ứng viên mã nguồn)

Nền RC1076, phiên bản 18.0.259rc1077. Không thay trọng số, model mặc định, thuật toán VAD/ASR, hoặc cách người dùng phê duyệt phụ đề. Không yêu cầu tải model mới.

## 1. Nguồn dữ liệu và đường xử lý chính thức

- MainWindow giữ layout, queue, bảng và Timeline. Mixin `video_recovery_controller.py` tiếp nhận 19 phương thức hiện có, bao gồm nhận dạng tại điểm, quét vùng thiếu, phục hồi theo vùng, pipeline tự động và duyệt/bổ sung. Không tạo worker hoặc hàng đợi thứ hai. Chức năng OCR, nhận dạng toàn video, kiểm chứng timecode/nội dung và mixed-review giữ adapter cũ.
- Đường chính: controller → `dialogue_recovery.scan_uncovered_audio` → bản đồ lời nói đã xác minh nguồn → `subtitle_completion.CompletionRun` → `recognize_timeline_regions` → packed/deep/independent evidence → duyệt → `subtitle_transaction` → cập nhật bảng, Timeline, phiên làm việc → tính lại độ phủ → tiếp tục hoặc kết thúc phiên có giới hạn.
- `speech_workspace.coverage_rows` chuẩn hóa speaker và karaoke cho các tuyến controller/bộ đếm; Timeline hiện tại giữ cấu trúc hàng 5 cột. `coverage_snapshot` dùng phép quét khoảng đã chuẩn hóa một lần, báo riêng vùng từ 100 ms, phần nhỏ hơn 100 ms, tổng thiếu và tổng bằng chứng, không đếm chồng lặp. Câu mặc định có speaker/karaoke giữ trạng thái được bảo vệ, không tự điền. Preflight lồng tiếng vẫn cố ý cảnh báo cả nội dung mặc định đã gán vai.
- `CompletionRun.plan` dùng phép quét khoảng chung để loại vùng đã điều phối. Lượt chưa hoàn tất vẫn có thể được thử lại trong phiên mới; không tự lặp trong cùng phiên. Vấn đề đề xuất cắt qua nhiều vùng: khóa các vùng thật sự giao nhau, giữ chứng cứ của vùng độc lập; đề xuất hoàn toàn ngoài phạm vi làm mất xác nhận cả lượt.
- Kiểm tra nguồn đã nạp, chữ ký nguồn, trạng thái bảng và cấu hình ở các điểm nhận callback, sau modal duyệt và trước giao dịch. Nếu không áp dụng được đề xuất đã chọn, dừng trước ghi checkpoint/tiếp tục; giữ vùng để kiểm tra lại. Khóa vai thay đổi làm hủy đối chứng nội dung, kể cả chế độ tự động. Bản đồ quét lệch thời lượng hơn 1 giây hoặc sai loại nhạc/hội thoại không được xuất bản.
- Không tuyên bố phụ đề đầy đủ chỉ vì không phát hiện vùng từ 100 ms. Phần biên nhỏ được hiển thị và hướng tới kiểm chứng timecode; cổng dừng phân biệt lỗi/hoãn đối chứng với vùng còn nghi thiếu đã thử.

## 2. Chính sách checkpoint

Giữ nguyên cache inference ASR và checkpoint Truyện dài. Nâng namespace stop/empty scheduling và khóa snapshot reviewed-batch vì RC1076 có thể đánh dấu lượt hoàn tất khi đối chứng xung đột bị hoãn hoặc lỗi. Không dùng marker lịch sử chưa đủ tiêu chí để bỏ vùng; lần đầu có thể phải kiểm tra lại, nhưng cache decode hợp lệ vẫn có thể được tận dụng. Không xóa dữ liệu cũ. Pipeline lịch sử giữ được các công đoạn khác; công đoạn recover mở lại nếu thiếu chứng cứ scheduling mới. Không tự động xác nhận khoảng lặng, nội dung, hoặc áp dụng đề xuất chưa duyệt.

## 3. Kiến trúc

Bản đồ AST báo cả chu trình và import, không phải call graph runtime.
Số method trực tiếp MainWindow 410 → 391; số dòng main.py 14066 → 13467; import nội bộ của main 203 → 197; 7 nhóm vòng còn nguyên. Module Python tăng từ 490 lên 491, cạnh import tăng từ 1847 lên 1871 vì thay đổi ranh giới trách nhiệm. Không khẳng định toàn bộ graph nhẹ hơn hoặc tách xong mọi controller.

## 4. Nghiệm thu

`reports/rc1077/acceptance.json`: cổng nguồn, kiểm tra cú pháp, nhóm unittest và benchmark đối chứng. Benchmark dùng dữ liệu hình học tổng hợp 25.000 vùng/16.666 câu, đo median 9 lượt và peak cấp phát Python qua tracemalloc; thêm PCM WAV 6 giây tự tạo với detector giả lập, kiểm thử phân luồng và lỗi mô phỏng. Không phải benchmark model thật, RAM toàn chương trình, DPI hoặc tốc độ ASR. So sánh digest vùng và số liệu cũ, lịch điều phối và dấu vết PCM, phát hiện lỗi hoãn/lỗi runtime/cắt biên. Thông số đo cụ thể và kết quả trong benchmark.json; không suy diễn sang media thực.

Sau khi cài môi trường đúng trên Windows 11, chạy:
    VERIFY_RC1077.bat --baseline "D:\RC1076\VNVoice"
    BENCHMARK_RC1077.bat --baseline "D:\RC1076\VNVoice"
    VERIFY_RC1077_FULL.bat --models --speech "D:\test\speech.wav"

Cổng nguồn yêu cầu baseline đúng phiên bản. Full regression (bao gồm pytest), smoke GUI Qt, DPI Windows, Portable Offline và benchmark model trên audio có nhãn chưa được thực hiện trong môi trường này. Một số test lịch sử chỉ chuyển vị trí tìm mã sau refactor; không thay tiêu chí. Cổng benchmark không bắt buộc thời gian tuyệt đối vì phụ thuộc hệ thống; gate parity và sửa lỗi là bắt buộc.

## 5. Hướng phát triển

Tiếp tục tách bộ điều phối nhận dạng toàn video, timing và mixed review; dùng dữ liệu nhãn thật để đo missing recall, CER/WER, sai lệch timecode, wall time và peak RAM. Giữ phân biệt bằng chứng âm học, kết quả ASR, đề xuất và xác nhận của người dùng.
