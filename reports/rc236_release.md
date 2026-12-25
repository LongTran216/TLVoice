# VNVoice Studio 18.0.6rc236 — Unified Performance Foundation

Trạng thái: ứng viên mã nguồn; không phải bản Production/Portable Offline đã nghiệm thu. Nền RC235; không thêm dependency hoặc engine AI.

## Thay đổi

- Dùng chung lease Whisper CPU/int8 giữa ASR toàn video và kiểm chứng vùng/câu khi cùng factory, đường dẫn, fingerprint model và số luồng. Giữ tối đa 90 giây khi đủ RAM khả dụng (ít nhất 5 GiB); Eco, áp lực RAM, chuyển sang tác vụ không tương thích hoặc lỗi sẽ giải phóng lease. Phạm vi một tiến trình, không chia sẻ object native giữa các process. Không thay thông số suy luận mặc định.
- Ngân sách CPU chốt ở lúc tiếp nhận tác vụ, có thể giảm theo RAM; không tự tăng giữa phiên. Phiên ONNX đọc metadata OCR giới hạn luồng, không đổi cấu hình suy luận OCR chính.
- Cache bằng chứng RAM kiểm tra fingerprint cache đĩa; không tái sử dụng giá trị cũ nếu tệp bị xóa, sửa hoặc hỏng. Giữ kiểm tra checksum và hủy tác vụ. Thêm thống kê cache process-local ở các đường PCM, ASR, bằng chứng vùng, embedding, phân vai, narration. Không diễn giải delta process-local là hit rate toàn hệ thống hay toàn bộ một tác vụ.
- Quét, đồng bộ và xác định tình trạng nguồn giọng trong worker riêng, không thực hiện I/O quét thư mục trực tiếp trên GUI. Chặn thay đường dẫn lúc đang quét; kết quả cũ không áp dụng cho nguồn mới. Không chạy lại reconcile nếu thư mục, hồ sơ và trạng thái nguồn không đổi. Gỡ hồ sơ mất nguồn yêu cầu xác nhận, kiểm tra lại điều kiện trước commit, không xóa file âm thanh. Di chuyển thư viện (copy tệp) là thao tác riêng, chưa chuyển sang worker.
- ETA theo công đoạn đo được bằng median tốc độ xử lý gần nhất; không xuất ETA khi thiếu dữ liệu, tốc độ không ổn định, đổi tổng khối lượng hoặc cache nhảy tức thời. Không phải ETA toàn tác vụ. Giữ tiến trình có trọng số đã có.
- Đồng bộ định danh package và portable RC236. Giữ nguyên script và báo cáo phiên bản cũ.

## Kiểm thử

Môi trường kiểm thử: Linux, Python 3.13.5, FFmpeg có sẵn. Không có PySide6, Faster-Whisper, Sherpa-ONNX, VieNeu hoặc ONNX Runtime/model thực. Không coi kiểm thử giả lập là suy luận thực tế.

Lượt regression đầu tiên trong quá trình sửa đổi: 2461 pass, 11 fail, 6 skip. Đã xử lý các lỗi đã phát hiện: cache disk/RAM không nhất quán, fixture DB của test narration thiếu nguồn dữ liệu, AST harness hàng đợi thiếu import time, thứ tự close guard và văn bản retry. Test cache được cập nhật để kiểm tra riêng RAM, disk và hỏng dữ liệu, không loại bỏ kiểm tra. Nhóm test mới RC236: 5 pass (CPU ceiling, model lease, ETA, thư viện không reconcile lặp, cache counter). Kết quả toàn bộ mã nguồn cuối: 2477 pass, 6 skip, 0 fail trong 148,96 giây; exit code 0. Compileall thành công. Xem rc236_full_tests.txt. Sáu test bị bỏ qua theo điều kiện sẵn có của bộ test; không coi là đã đạt.

## Hiệu năng

Kiểm thử giả lập: hai lần lấy Whisper cùng identity nạp một lần; chuyển tác vụ không tương thích giải phóng lease. Năm lần auto scan không đổi không gọi lại reconcile. Không suy ra mức tăng tốc AI từ các số đếm này. Ví dụ giả định hai tác vụ mỗi tác vụ có 10s nạp model và 60s suy luận: bỏ một lần nạp sẽ giảm 140s xuống 130s (~7,1%), chưa tính overhead. Không phải benchmark trên Windows.

## Cổng nghiệm thu còn thiếu

- Windows 11/Python 3.11, PySide6 và DPI 100–200%, thiết bị thật và thử tương tác thư viện.
- Benchmark A/B RC235/RC236 với cùng CPU, RAM 16GB, model, dữ liệu, chế độ cache lạnh/nóng; đo RTF, thời gian stage, Peak RAM và CER/WER/DER/timecode.
- Suy luận thật ASR/TTS/Sherpa/OCR, nghiệm thu Portable Offline.
- Phạm vi chưa hoàn tất so với đề xuất RC236 rộng: scheduler dự báo tài nguyên/model đa tiến trình, quản lý vòng đời thống nhất mọi engine, ETA toàn pipeline. Không đánh dấu đã hoàn thành; không chuyển RC237 trước khi đóng các cổng nghiệm thu đã thống nhất.

Trên Windows: cài đặt bằng INSTALL.bat nếu môi trường chưa sẵn sàng, chạy VERIFY.bat. Sau đó chạy `VERIFY_PRODUCTION.bat --output reports\rc236_windows --tests --models --speech "D:\sample.wav"` với WAV lời thoại thật và thư mục báo cáo chưa tồn tại. Dùng VERIFY_DPI.bat và quy trình Portable hiện có. Các lệnh này không thay thế benchmark A/B đầy đủ.
