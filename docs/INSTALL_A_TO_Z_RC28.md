# VNVoice Studio 18 RC28 — Cài đặt từ A đến Z (Windows 11 x64, CPU)

## 1. Trước khi cài
- Giải nén ZIP vào thư mục không nằm trong ZIP, ví dụ G:\VNVoice_18\VNVoice.
- Đóng VNVoice. Sao lưu thư mục data, models, tools, cấu hình và dự án. Không xóa .venv đang hoạt động. Khi chuyển ổ đĩa, môi trường Python có thể chứa đường dẫn tuyệt đối: cài lại môi trường bằng bộ cài nếu không chạy được; không coi .venv sao chép là portable.
- Kết nối Internet cho lần chuẩn bị đầu tiên, có đủ dung lượng cho cache, model và thư viện. Cần Windows WinGet nếu thiếu Tesseract/Poppler. Không cần CUDA/NVIDIA. Một số bộ cài hệ thống có thể hiện UAC. Không có model/API key trong ZIP.

## 2. Một lệnh cài đầy đủ
Trong PowerShell:
```powershell
cd G:\VNVoice_18\VNVoice
.\INSTALL_ALL.bat
```

## 3. Tận dụng model từ bản cũ
```powershell
.\INSTALL_ALL.bat -ImportRoot 'D:\tool\VNVoice_RC7\VNVoice'
```
Đường dẫn tìm kiếm bổ sung cho Sherpa, Voice Classifier, Whisper và import ASR độc lập. Các thành phần khác dùng cache/vị trí chuẩn hiện có, không tự quét toàn bộ ổ đĩa. Với ASR đã có sẵn, không cần cài lại toàn bộ:
```powershell
.\INSTALL_ASR.bat --model all --offline --import-root 'D:\tool\VNVoice_RC7\VNVoice'
```
Hoặc đặt hai gói .tar.bz2 chính thức vào G:\ASR_Downloads và dùng:
```powershell
.\INSTALL_ASR.bat --model all --offline --import-root 'G:\ASR_Downloads'
```
Tên gói: sherpa-onnx-paraformer-zh-small-2024-03-09.tar.bz2 và sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17.tar.bz2. Chỉ tải từ https://github.com/k2-fsa/sherpa-onnx/releases/tag/asr-models . Các file được kiểm tra bằng suy luận và ghi checksum cục bộ; không phải checksum đối chiếu nhà phát hành.

## 4. Nếu lỗi SSL
Bộ tải ASR dùng CA hệ thống và certifi. Nếu Python lỗi xác thực chứng chỉ trên Windows, thử curl.exe hệ thống qua HTTPS, giữ xác thực TLS. Nếu vẫn lỗi: kiểm tra ngày giờ, Windows Update, CA proxy/antivirus. Nếu mạng có CA riêng đã được quản trị viên xác nhận, đặt biến VNVOICE_CA_BUNDLE trỏ tới PEM CA đó. Không dùng -k hoặc tắt SSL. Tải thủ công bằng trình duyệt và import offline nếu cần.

## 5. Kiểm tra / sửa từng thành phần
```powershell
.\SCAN_ENVIRONMENT.bat
.\INSTALL_ASR.bat --model all
.\INSTALL_ASR.bat --model all --offline
.\INSTALL_OCR.bat --profile fast --language chi_sim+eng+vie
.\INSTALL_RAPIDOCR.bat
.\VERIFY_ALL.bat
.\VERIFY_WORKSPACE.bat
.\VERIFY_DPI.bat
```

## 6. Khởi động không cần uv
```powershell
.\START_VNVOICE.vbs
```
Hoặc `.\RUN.bat` để nhìn log console. Chạy kiểm tra bằng `.\VERIFY.bat` nếu chỉ cần core + pytest.

## 7. Offline / nhật ký
`INSTALL_ALL.bat -Offline` chỉ tận dụng cache, không tự tải. Nếu thiếu cache/lock hoặc không xác minh được VieNeu offline, trả trạng thái chưa đầy đủ. `VERIFY_ALL.bat` dành cho môi trường đã cài. Xem reports/install-state.json, reports/install-*.log, reports/model_readiness.json. Không cần gửi API key hoặc HF token khi báo lỗi. Bộ cài không thay thế quy trình nghiệm thu Windows sạch, không đảm bảo độ chính xác AI, không tạo bản Portable sẵn model.
