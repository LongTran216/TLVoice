# RC561 – Workspace consolidation (bản ứng viên nguồn)

## Thay đổi thực hiện
- ASR mặc định ưu tiên Medium/Small trước Large; chọn fallback đã cài khi ONNX không phù hợp. Kiểm tra lại trước nhận dạng, gom sự kiện gõ ngôn ngữ 250 ms và bỏ một kết nối kiểm tra trùng.
- Beam chỉ hiện trong chế độ thủ công. Ca nhạc không chọn được ONNX hội thoại. Đối chứng SenseVoice yêu cầu model và ngôn ngữ phù hợp; tự sửa yêu cầu tiếng Trung và cả hai model. Preset GUI không bật đối chứng thử nghiệm tự động.
- Phân vai: không chuyển yêu cầu sửa cụm thử nghiệm khi số người nói đã cố định; vô hiệu hóa chọn model phân loại khi không dùng phân loại; ghi rõ cache dùng chung.
- Dịch: thu gọn phương thức API và cache vào tùy chỉnh riêng, không đổi thuật toán hay dữ liệu.
- Benchmark: nhóm lượt theo clip một lần thay vì quét lại toàn bộ cho từng clip. Không thay đổi công thức chấm.
- Cài phụ thuộc model hình ảnh: bổ sung CREATE_NO_WINDOW cho subprocess Windows.
- Không thêm model/dependency, không xóa dữ liệu hoặc tính năng có người dùng phụ thuộc.

## Bằng chứng và giới hạn
- 86 kiểm thử chọn lọc PASS trên Linux/Python 3.13; compileall mã nguồn PASS. Không phải môi trường Windows/Python 3.11 mục tiêu.
- Lượt chạy rộng bắt đầu khi còn RC560, mã nguồn được chỉnh trong lúc chạy: 4986 pass, 13 fail, 7 skip. Không phải baseline sạch hoặc nghiệm thu RC561. 4 lỗi nhất quán phiên bản và lỗi cờ console đã kiểm lại trong nhóm chọn lọc. Các lỗi khác chưa xác định nguyên nhân đầy đủ; không bỏ hoặc sửa test để che lỗi.
- Không có PySide6/model thực tế: chưa xác nhận GUI/DPI, ASR/TTS/Sherpa/OCR inference, RAM, tốc độ video thật hoặc độ chính xác. Không có benchmark A/B thực tế mới.
- Chỉ chỉnh các điểm đã nêu, chưa hoàn tất tái cấu trúc 370 module, chưa tối ưu toàn bộ Timeline, Preview, OCR, TTS, story, music, xuất video. Không được xem là bản hoàn thiện toàn diện hay portable offline chứa model.

## Nghiệm thu trên Windows
1. Giải nén riêng, giữ nguyên RC560, dùng môi trường Python 3.11 và model hiện có; chạy INSTALL.bat nếu cần thiết lập môi trường. Chạy VERIFY.bat, VERIFY_GUI.bat và VERIFY_DPI.bat.
2. Kiểm tra đổi ngôn ngữ nhanh, ONNX → ca nhạc, Beam thủ công, SenseVoice thiếu model, tự sửa không phải tiếng Trung, chế độ Nhanh, preset chuyên sâu.
3. Kiểm tra phân vai với số người tự động/cố định, tắt phân tích chất giọng, giữ khóa vai; mở/đóng tùy chỉnh dịch; kiểm tra không bật tác vụ thử nghiệm ngoài ý muốn.
4. Chạy A/B theo docs/RC560_RECOGNITION_AB_VI.md trên cùng media/model/hardware, thay đường dẫn target bằng RC561. Chỉ công bố tăng tốc hoặc chính xác khi kết quả đạt gate.
