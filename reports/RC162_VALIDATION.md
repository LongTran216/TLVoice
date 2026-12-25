# RC162 validation

- Python trên Linux, kiểm thử chọn lọc: 157 passed, 0 failed (11.65s), xem `rc162_pdf_smoke/regression.log`.
- Nhóm RC150–RC162, pipeline, integrity, text, v32, encoder, subtitle removal và timed regions. Nhóm mới bao gồm chapter reuse, resume, audio hỏng, PDF OCR/cache, giới hạn đoạn, MP3 trực tiếp, worker subprocess thực đọc checkpoint có sẵn, hủy trước khi khởi động.
- FFmpeg thật trong các test audio/video; TTS mô phỏng. Không dùng VieNeu/Sherpa thật hoặc GUI Windows. Worker thực được kiểm tra với audiobook đã tạo bằng engine giả lập, không phải inference model native.
- PDF tổng hợp 3 trang tiếng Anh: 2 trang lớp chữ, 1 trang ảnh. Poppler và Tesseract thật, OCR chọn lọc trang ảnh. Hai lần trả đúng ba dòng theo thứ tự và không còn trang thiếu. Lần đầu 0.856s, lần cache 0.002s, môi trường và mẫu nhỏ này không đại diện cho tài liệu dài. Không đánh giá độ chính xác OCR tổng quát.
- Không chạy toàn suite; không có nghiệm thu EPUB thật, GUI, Windows/portable, API dịch hoặc model AI thật. Không khẳng định giảm RAM đo thực hoặc tăng tốc TTS. Không thêm dependency.
