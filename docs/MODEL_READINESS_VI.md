# Cài đặt model mặc định
- `INSTALL.bat`: cài thư viện, chuẩn bị Sherpa, Voice Classifier + VAD, Whisper small, VieNeu. Có thể tải model qua Internet.
- `INSTALL.bat -Offline`: không gọi hàm tải model, VieNeu chưa xác minh; mã thoát 2 nếu chưa đủ.
- `INSTALL.bat -DependenciesOnly`: chỉ cài thư viện; trạng thái PARTIAL, mã thoát 2.
- `INSTALL.bat -SkipVieNeu`: bỏ qua suy luận VieNeu; trạng thái UNVERIFIED.
- Có thể đặt `VNVOICE_MODEL_SEARCH_ROOTS` bằng danh sách đường dẫn phân cách dấu chấm phẩy trên Windows. Tìm trong các thư mục VNVoice lân cận và cache Hugging Face Whisper small. Không quét toàn bộ ổ đĩa.
- Xem `reports/model_readiness.json` và log install. READY là kiểm tra suy luận mẫu, không phải chứng nhận độ chính xác.
