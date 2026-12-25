# RC1022 — Tùy chọn build offline

`BUILD_PORTABLE.bat -OfflineBuild -FFmpegBin "C:\ffmpeg\bin"` sử dụng Python, dependency cache và model đã có; uv không tải Python hoặc dependency qua mạng. Nếu thiếu tài nguyên, cần chuẩn bị trước. Không thay thế cách ly mạng vật lý hoặc nghiệm thu EXE. Xem docs/RC1022_VI.md.

# RC239 — Nghiệm thu thực thi Portable (bổ sung)

Bản này có worker `model_smoke` trong EXE và trình kiểm tra chạy đúng EXE đã đóng gói, không thay thế bằng Python nguồn. Phải build lại EXE từ **mã nguồn này**. Kiểm tra inventory vẫn được thực hiện trước khi nạp model.

Trên Windows 11/Python 3.11, cài sẵn dependency/model, chọn WAV có 5–30 giây lời thoại rõ ngay từ đầu (hai người nói nếu muốn quan sát phân vai). Đóng VNVoice và các tác vụ AI nặng trước khi chạy. Ví dụ, từ thư mục mã nguồn:

```powershell
.\VERIFY_PRODUCTION.bat --output reports\rc239_source_windows --tests --test-shard-size 20 --models --speech "D:\sample.wav"
.\BUILD_PORTABLE.bat -FFmpegBin "C:\ffmpeg\bin"
```

Sau khi build thành công, ngắt kết nối mạng trên máy thử nghiệm và chạy (RC363 trở đi, tên bundle được lấy trực tiếp từ phiên bản mã nguồn):

```powershell
$portableName = & uv run --no-sync python portable_build/verify_portable.py --name
.\VERIFY_PORTABLE_RUNTIME.bat --portable "dist\$portableName" --speech "D:\sample.wav" --output "reports\rc239_portable_windows" --model small
```

Thư mục báo cáo phải mới, nằm ngoài bundle. `--timeout` là số giây tối đa mỗi engine (mặc định 900). TTS, ASR và Sherpa chạy nối tiếp, riêng từng EXE worker, với profile/log riêng và file media tạm được dọn sau khi chạy bình thường. Dừng đột ngột có thể để lại thư mục media tạm trong báo cáo. Đường kiểm tra ASR/Sherpa dùng FFmpeg đóng gói, WAV đầu vào tối đa 30 giây; TTS dùng câu tiếng Việt thử nghiệm. Các biến offline là chỉ dẫn cho runtime, **không phải sandbox mạng**. Công cụ không tự tắt mạng hoặc chứng nhận rằng máy đã ngắt mạng. Mã thoát 0 chỉ có nghĩa các kiểm tra smoke đã đạt; mã 2 là chưa đầy đủ.

Báo cáo `portable_runtime.json` có SHA-256 EXE/WAV, kiểm tra inventory, thời gian từng engine, phiên bản, trạng thái frozen, dữ liệu kết quả và trạng thái từng worker. Không phải hash toàn bộ bundle. Không suy ra CER, DER, tốc độ sản xuất, chất lượng clone giọng hoặc chứng nhận release từ smoke. Kiểm tra thủ công thêm khởi động GUI từ EXE, thao tác thực, DPI vật lý 100/125/150/175/200% và chức năng offline thực tế. Báo cáo có thể chứa đường dẫn lỗi cục bộ; kiểm tra trước khi chia sẻ. Không cần gửi WAV gốc hoặc file thư viện để cung cấp kết quả smoke.

---

# RC178 — Bộ đóng gói Portable Candidate

Windows 11 x64, Python 3.11, uv, CPU-only. Cài bằng INSTALL.bat. Chuẩn bị FFmpeg và model trước khi build. Không đóng gói dữ liệu cá nhân hoặc API key.

```powershell
.\INSTALL.bat
.\INSTALL_MODELS.bat --model sherpa
.\INSTALL_ASR.bat --model small
.\BUILD_PORTABLE.bat -FFmpegBin 'C:\ffmpeg\bin'
```

Sherpa cần nằm trong `models/sherpa_onnx` của dự án (sao chép từ thư mục model hiện dùng nếu cần). VieNeu cần cache SDK thực tế trong `models/hf_home`; thử tạo giọng offline để xác nhận. Nếu muốn tải model trong bước build, gọi `portable_build/build_portable.ps1` trực tiếp không dùng `-SkipModelDownload`, tùy chọn `-VieNeuRepo OWNER/REPO` chỉ khi biết chính xác repo SDK cần. Không cam kết một repo đủ cho toàn bộ SDK.


RC178: tên file EXE, thư mục build, launcher, ZIP và trình kiểm tra cùng sử dụng `VNVoice_Studio_18_RC178`. Kiểm tra file thành công chỉ xác nhận ứng viên đóng gói, không xác nhận suy luận offline hoặc GUI.

RC178 kiểm tra bắt buộc `vieneu_prefill.onnx` và `vieneu_decode_step.onnx` trong cùng snapshot Turbo dưới `models/hf_home/hub`; file liên kết ra ngoài gói không được chấp nhận. Đây chỉ là inventory, codec và suy luận vẫn cần nghiệm thu offline.

RC199: đồng bộ tên EXE với script build và kiểm tra tĩnh; không đồng nghĩa đã nghiệm thu worker trong EXE.
