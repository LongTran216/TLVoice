# VNVoice RC4 – Sửa log Qt và hoàn thiện chẩn đoán runtime

## 1. Sửa cảnh báo Qt

- Thay handler cũ vốn ghi mọi thông điệp Qt thành `WARNING` bằng bộ phân loại theo `QtMsgType`.
- Thông báo thông tin phiên bản Qt Multimedia không còn bị ghi nhầm thành cảnh báo.
- Chỉ thông báo Windows `QEventDispatcherWin32Private::registerTimer ... downgrading to a coarse one...` được hạ xuống `DEBUG`.
- Cảnh báo Qt khác vẫn là WARNING; lỗi Critical/Fatal vẫn là ERROR/CRITICAL.
- Không thay đổi timer nội bộ của Qt Multimedia, không can thiệp đồng hồ hệ thống và không tắt toàn bộ cảnh báo.

**Lưu ý kỹ thuật:** Qt 6.12.1 bắt đầu phát cảnh báo này khi timer chính xác được chuyển sang timer coarse. Theo báo cáo sự cố Qt được tìm thấy, hành vi fallback đã tồn tại trước đó; thay đổi là thông báo cảnh báo mới. Vì vậy RC4 giảm log lặp lại mà không tuyên bố đã thay đổi độ chính xác timer hoặc tốc độ phát video/âm thanh.

## 2. Chẩn đoán thư viện tùy chọn

Báo cáo GPU hiện phân biệt rõ thư viện tùy chọn chưa cài với lỗi CUDA:

- ASR: `faster_whisper` và `ctranslate2`; lệnh cài: `uv sync --extra subtitle_offline`.
- OCR: `cv2`, `PIL`, `pytesseract`, `pdf2image`; lệnh cài: `uv sync --extra ocr`.
- VieNeu TTS tùy chọn: `vieneu`; lệnh cài: `uv sync --extra tts_vieneu`.

`DIAG_PERFORMANCE_940MX.bat` vẫn chỉ chẩn đoán, không chạy inference và không tự cài thư viện.

## 3. Cài thư viện tùy chọn

Chạy `scripts/INSTALL_PERFORMANCE_EXTRAS_940MX.bat` nếu muốn cài cả ba nhóm ASR/OCR/VieNeu. Script hỏi xác nhận trước khi cài. Script chỉ cài Python packages, không tải trọng số mô hình và không cài driver CUDA.

Có thể cài riêng từng nhóm bằng các lệnh `uv sync --extra ...` tương ứng.

## 4. Giới hạn xác minh

- Đã chạy unit tests cho bộ phân loại Qt, GPU runtime và runtime diagnostics.
- Đã compile mã nguồn.
- Chưa thể xác nhận trực tiếp trên Windows/940MX rằng log khởi động của máy người dùng đã sạch; cần chạy RC4 trên laptop đích.
- Hạ mức log của timer fallback không làm thay đổi cách Qt lên lịch timer. Nếu ứng dụng thực sự giật/đứng hoặc timer không kích hoạt, cần log riêng và kiểm tra luồng UI/Multimedia, không coi việc ẩn thông báo là cách sửa lỗi hiệu năng.

## 5. Kết quả kiểm thử gói RC4

- `compileall` cho `src/vnvoice` và `scripts`: đạt.
- Nhóm Qt/GPU/runtime diagnostics và hồi quy TTS/cache/ASR/media: 39 passed.
- Nhóm startup/runtime/workspace/lifecycle liên quan: 85 passed.
- Tổng hai lượt kiểm thử chọn lọc: **124 passed**.
- Không tuyên bố full test suite đã pass.
- Không xác minh GUI/Multimedia, CUDA, NVENC hoặc thời gian xử lý thực tế trên laptop Windows 940MX trong môi trường đóng gói.
- `uv lock --check` không thể hoàn tất trong môi trường đóng gói vì chỉ có Python 3.13.5 trong khi dự án yêu cầu Python 3.11; uv cần tải CPython 3.11 nhưng môi trường không có kết nối mạng. `pyproject.toml` và `uv.lock` không bị thay đổi trong RC4.
