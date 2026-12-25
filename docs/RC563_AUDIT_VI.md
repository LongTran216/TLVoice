# RC563 – Dirty-region Timeline & Preview Consolidation

## Phạm vi
Tiếp tục từ ZIP RC562, không thêm model, thư viện hoặc tùy chọn. Chỉ thay đổi hai module Timeline/Preview và metadata phát hành. Giữ toàn bộ cơ chế kéo thả, nhóm, snap, zoom, cache, hợp đồng API và logic model hiện có. Không tuyên bố hoàn thiện toàn diện các tác vụ khác.

## Thay đổi
- `TimelineCanvas.paintEvent`: dùng bounding rectangle của sự kiện paint (nới hai pixel), chỉ duyệt waveform trong khoảng pixel cần vẽ bằng tìm kiếm nhị phân. Không tính lại hình học waveform. Truy vấn cue theo cửa sổ thời gian tương ứng, nới thêm biên cho block tối thiểu 4px và viền. Giữ các cue đang kéo trong danh sách, kể cả ngoài vùng. Khi cả lớp phụ đề và vai đều ẩn thì không truy vấn cue. Giới hạn truy vấn vùng speech/gap tương tự; không vẽ lại nhãn track nếu vùng dirty không chạm cột nhãn. Qt vẫn chịu trách nhiệm clipping, thumbnail/thước thời gian giữ cách vẽ hiện có. Với hai strip repaint xa nhau, bounding rectangle có thể rộng hơn nhiều, hiệu quả giảm; không tuyên bố tối ưu mọi frame.
- `ProTimeline.set_selected`: chỉ gọi setters khi text/tooltip/enabled khác giá trị thực tế; chỉ yêu cầu repaint khi row, nội dung cue hoặc tập chọn nhóm thay đổi. Vẫn phục hồi nhãn sau kéo thả dù row không đổi. Không thay đổi Inspector chính.
- `ProTimeline.set_data`: vẫn yêu cầu repaint khi nội dung cue thay đổi; chỉ tính lại scroll range và lên lịch lấy preview chi tiết khi thời lượng thay đổi. Không phụ thuộc vào repaint của selection để cập nhật những cue khác.
- Dùng `timeline_media.source_signature` ở controller, đồng nhất với cache bên dưới, bổ sung ctime trong key. Không khẳng định fingerprint nội dung tuyệt đối; ý nghĩa ctime trên Windows/Python 3.11 có thể khác Linux. Cache preview cũ có thể phải tạo lại một lần vì key mới.

## Đối chứng
`PYTHONPATH=src python scripts/benchmark_rc563_timeline.py` (PowerShell: `$env:PYTHONPATH='src'; python scripts/benchmark_rc563_timeline.py`). Dữ liệu giả lập 10.000 cue, viewport 1920px, vùng dirty 5px mở rộng thành 9px. RC562/RC563: 10000/81 ứng viên cue; 1736/9 điểm waveform. Chỉ đo số ứng viên, không đo thời gian Qt/FPS/RAM, không đại diện mọi frame. 100 lần gọi selection cùng row/cue/group không đổi: 1 cập nhật ban đầu + 100 lần không đổi, không gọi thêm repaint/setText/setToolTip (test mô phỏng).

## Kiểm thử và giới hạn
Xem reports/RC563_TESTS.txt. Năm test mới: đối chứng lát waveform, cửa sổ dirty bảo toàn cue, idempotent selection và đổi nhóm, cập nhật dữ liệu/thời lượng, source signature. Môi trường Linux/Python 3.13; thiếu PySide6 và model đầy đủ. Chưa đo FPS, GUI/DPI, RAM hay inference trên Windows. Không thêm model/dependency. Chưa hoàn tất OCR/TTS/ASR/xuất video hay các phần tồn đọng toàn diện.

## Nghiệm thu Windows
Giải nén sang thư mục riêng; chạy VERIFY.bat, VERIFY_GUI.bat, VERIFY_DPI.bat. Thử phát video dài, zoom 100%–6400%, seek xa/gần, kéo mép/nhóm cue, hiện/ẩn track vai và phụ đề, thay đổi độ dài cue, đổi nguồn media và mở lại timeline. Kiểm tra không mất hình waveform, khối phụ đề hoặc nhãn track, đúng thứ tự và thời gian. Đối chứng CPU/FPS trên cùng máy/cùng dự án. Không xóa model hoặc dữ liệu cũ.
