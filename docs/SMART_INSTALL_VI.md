# Cài đặt và kiểm tra thông minh

Mở PowerShell trong thư mục VNVoice sau khi giải nén.

- ` .\SCAN_ENVIRONMENT.bat ` : chỉ xem thành phần hiện có, không tải hoặc cài.
- ` .\INSTALL.bat -ScanOnly ` : tương tự, có nhật ký trong reports.
- ` .\INSTALL.bat ` : cài đặt bình thường, tận dụng Python 3.11, uv, FFmpeg và cache thư viện uv khi có.
- ` .\INSTALL.bat -Offline ` : không tải uv/FFmpeg hoặc model; uv dùng cache offline. Có thể báo thiếu nếu chưa đủ cache, thư viện hoặc lockfile.
- ` .\INSTALL.bat -FullTests ` : chạy thêm bộ kiểm thử sau cài đặt.

Nếu FFmpeg đặt ở thư mục riêng, ví dụ `E:\Apps\FFmpeg\bin`, đặt `$env:VNVOICE_FFMPEG_BIN='E:\Apps\FFmpeg\bin'` trước khi cài/chạy ứng dụng. Thư mục cần có ffmpeg.exe và ffprobe.exe chạy được. C:\ffmpeg\bin được dò tự động. Không bắt buộc sao chép FFmpeg vào thư mục dự án.

Tesseract và Poppler được kiểm kê; chưa tự động tải/cài hai công cụ này. Thư viện Python vẫn được quản lý riêng bằng uv trong .venv để tránh xung đột. Cài OCR tài liệu là tùy chọn; không đưa OCR+OpenCV trở lại quy trình xóa phụ đề video.

Cache timeline mặc định: `%LOCALAPPDATA%\VNVoice\preview-v1`. Giới hạn mục tiêu 128 MiB. Có thể đặt `VNVOICE_DISABLE_PREVIEW_CACHE=1` để tắt cache ổ đĩa, hoặc `VNVOICE_PREVIEW_CACHE` để chọn thư mục. Có thể xóa cache sau khi đóng chương trình; không xóa dữ liệu dự án hay giọng nói.
