# RC152 – Unified Recognition Workspace

Nền tảng: RC151; Windows 11 CPU-only, RAM 16 GB, offline. Không thêm dependency, không thay engine hoặc tải model tự động.

## Thay đổi
- Một bộ chọn nguồn (ASR, Hybrid tiếng Trung, phụ đề mềm) và một nút Bắt đầu nhận dạng. Trích phụ đề mềm không tải model; ẩn các thiết lập ASR không liên quan. OCR độc lập vẫn không được đưa trở lại trang ASR.
- Nút ưu tiên chính xác tiếng Trung chuyển vào tùy chỉnh nâng cao. Giữ các tùy chọn nâng cao, model, xác nhận thay dữ liệu, kiểm tra nguồn và xem xét kết quả Hybrid.
- Chuẩn hóa tùy chọn trước khi chạy. Nhanh dùng timecode nhanh, không chạy kiểm chứng phủ lời/đối chứng độc lập/tự sửa, không kích hoạt recall_auto. Bộ lọc audio thủ công (nếu người dùng đã chọn) vẫn được giữ. Các chế độ khác giữ cấu hình đã chọn; tắt kiểm chứng khoảng trống nếu không bật phục hồi. Model ONNX không nhận tùy chọn riêng của Whisper.
- Chính sách Hybrid tập trung trong recognition_workspace.py, giữ profile RC151: adaptive dùng smart_hybrid 8 FPS, tinh chỉnh có chọn lọc, không tự chạy phục hồi đa engine.
- Hủy các hộp thoại trước khi xếp hàng không còn đặt trạng thái ASR đang chạy. Hộp thoại xác nhận ROI và báo cáo Hybrid vẫn giữ nguyên để bảo vệ dữ liệu; chưa hợp nhất chúng thành một dialog.
- Ghi JSON hiệu năng tự động trong thư mục projects/recognition_reports (đường dẫn tuyệt đối trong tooltip), cho worker ASR, Hybrid và tìm ROI. Đo thời gian chạy thực, trạng thái hoàn tất/lỗi/hủy, số câu (ASR), quan sát tiến trình, telemetry Whisper và OCR nếu có. Không ghi nội dung lời thoại. Lỗi ghi báo cáo không làm mất kết quả. Báo cáo duy nhất mỗi lượt, không ghi đè báo cáo đối chứng do người dùng chọn.
- Không phải benchmark tốc độ: các mốc progress là thời điểm quan sát nhãn, không phải thời lượng suy luận chính xác; wall time không bao gồm chờ hàng đợi, hộp thoại hay xuất phụ đề ở GUI.

## Kiểm tra thực tế
1. Giải nén thư mục riêng. Dùng môi trường/model tương thích của RC151 hoặc INSTALL.bat rồi VERIFY.bat. Không tự động đổi phiên bản dependency.
2. Chọn video và ASR; thử Nhanh, Thông minh trên cùng model. Kiểm tra số câu, timecode, trạng thái và JSON hiệu năng.
3. Chọn Hybrid (Trung), chọn ROI, lưu báo cáo và kiểm tra ứng viên. Dùng cùng ROI khi so sánh.
4. Chọn phụ đề mềm; xác nhận không cần Whisper. Thử đổi nguồn hoặc sửa phụ đề khi worker đang chạy.
5. Kiểm tra hủy tác vụ và lỗi model. Mở tooltip nhật ký để tìm thư mục báo cáo.
6. Dùng BENCHMARK_RECOGNITION.bat và docs/RC145_BENCHMARK_VI.md để đo model thật với bộ phụ đề chuẩn.

## Tồn đọng
Chưa kiểm thử trực tiếp PySide6 trên Windows, chưa đo model thật, chưa chứng minh giảm thời gian đầu-cuối. Chưa thay thuật toán OCR foreground, ASR batch, scheduler toàn hệ thống, unified timing. RC153 ưu tiên bộ nghiệm thu model thật và so sánh chính xác/tốc độ; các cải tiến thuật toán tiếp theo phải dựa trên kết quả đó. Giới hạn RC151 về lưới OCR, suy luận chính và khả năng dừng inference đang chạy vẫn còn. Không coi các bài kiểm thử mock là benchmark.
