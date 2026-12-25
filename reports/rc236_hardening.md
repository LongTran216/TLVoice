# VNVoice Studio 18.0.6rc236 — Recovery & Process Hardening

## Phạm vi và trạng thái

Tiếp tục từ `VNVoice_18_RC236_Unified_Performance_Foundation_Updated_Source.zip`, không đổi số phiên bản, không triển khai RC237 và không thêm engine/model/dependency. Bản này sửa các giới hạn đã ghi trong `rc236_completion.md`: giao dịch xuyên SQLite/settings khi bị kill, bảo vệ tiến trình AI native và một lỗi định tuyến worker phân vai trong executable đóng gói. Không dùng kết quả kiểm thử của bản cũ để chứng nhận bản mới.

## 1. Thư viện giọng: giao dịch phục hồi được

- `library_transaction.py`: khóa theo thư mục DB, nhật ký `voice_copy_intent` trong SQLite. Ghi intent trước khi tạo thư mục staging có UUID; ghi dấu nhận dạng file và SHA-256 trước khi publish. Trạng thái `committed` được cập nhật trong **cùng giao dịch SQLite** với đường dẫn giọng, không chỉ dựa vào sự tồn tại của file đích.
- `voice_storage.py`: preflight tất cả tên đích, copy theo khối 1 MiB, tính SHA-256 trong lượt copy (không đọc lại nguồn chỉ để tính hash), fsync file staging. Không ghi đè: rename không thay thế trên Windows, hard link cùng filesystem trên POSIX; trên POSIX flush thư mục đích một lần trước DB commit. Kiểm tra nguồn không thay đổi và compare-and-swap danh sách DB. Nguồn ban đầu luôn giữ nguyên.
- Khi khởi động lại, trạng thái pending chỉ dọn bản sao do giao dịch tạo, có dấu nhận dạng và checksum khớp, không còn tham chiếu DB. Bản sao bị thay thế, không xác minh được inode hoặc đang được tham chiếu được giữ lại và ghi cảnh báo. Trạng thái committed giữ bản sao; nếu mất đích đang được tham chiếu, có thể phục hồi từ staging/nguồn cũ đúng SHA-256. Nếu nguồn cũng mất/đã đổi nội dung thì không ghi đè hoặc tự xóa hồ sơ; giữ intent để người dùng xử lý. Thư mục đích không khả dụng thì giữ intent cho lần sau.
- `preferences.py`: ghi cài đặt bằng tệp tạm riêng, flush/fsync, atomic replace. Ý định đổi cài đặt của giao dịch được lưu cùng nhật ký; chỉ hoàn tất nếu cài đặt vẫn khớp bản trước giao dịch hoặc đã khớp bản đích. Nếu người dùng đã thay cài đặt bằng cách khác, không tự ghi đè. Lưu cài đặt thông thường và migration cùng dùng khóa thư viện.
- GUI/API thử recovery trước khi sử dụng thư viện; GUI thông báo trên status bar nếu không thể phục hồi. `RECOVER_LIBRARY.bat` là công cụ chẩn đoán (mặc định chỉ hiển thị); không cài thêm thư viện, không tải mạng.

### Công cụ phục hồi

Đóng các tác vụ đang thao tác thư viện trước. Chạy tại thư mục source đã cài:

```powershell
.\RECOVER_LIBRARY.bat
.\RECOVER_LIBRARY.bat --recover
```

Chỉ khi có xung đột cài đặt và đã kiểm tra muốn giữ cấu hình hiện tại, dùng:

```powershell
.\RECOVER_LIBRARY.bat --keep-current-settings
```

Lệnh này không đảo lại đường dẫn giọng đã commit; nó giữ settings hiện tại nếu settings mới trong intent xung đột. Kiểm tra lại `voice_dir` và các đường dẫn đã đăng ký. Nếu thư mục đích đang offline, kết nối lại ổ đĩa rồi dùng `--recover`. Nếu nguồn đã đổi và không còn bản khớp checksum, phục hồi bản gốc từ backup hoặc kiểm tra thủ công, không xóa DB. Với bản frozen portable, dùng source đã cài với `VNVOICE_DATA_DIR` trỏ đúng thư mục dữ liệu portable khi cần công cụ CLI; đóng portable trước.

## 2. Bảo vệ worker Windows

`managed_process.py` sử dụng Job Object có `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`. Khởi tạo tiến trình tạm dừng (`CREATE_SUSPENDED`), gắn vào Job, tìm luồng khởi tạo và resume sau khi gắn thành công. Handle Job không thừa kế, giữ tại tiến trình sở hữu. Nếu không gắn/resume được thì báo lỗi và dừng worker thay vì nạp AI không được quản lý. Khi owner bị kill sau khi gắn, OS đóng handle và kết thúc thành viên Job. Khi scope kết thúc bình thường hoặc lỗi, đóng Job cả khi tiến trình gốc đã thoát. Không bật cửa sổ console.

Áp dụng cho worker audiobook, dubbing, phân vai (kể cả FFmpeg do supervisor phân vai tạo), ACE-Step native và benchmark shared. Không bọc mọi subprocess ngắn/preview/Tesseract để tránh thay đổi chi phí hot path. Trên Linux giữ cơ chế subprocess và watchdog hiện có, không giả lập Job Object thật. Không thay đổi model, số luồng hoặc thuật toán nhận dạng trong lần cập nhật này.

Đây không phải CPU hard cap của OS. Khoảng rất ngắn giữa tạo process tạm dừng và gắn Job vẫn có thể để lại process tạm dừng nếu owner bị kill đúng thời điểm; không được resume để nạp model. Cần xác nhận thực nghiệm trên Windows 11, đặc biệt quyền Job Object, môi trường nested Job/antivirus và tiến trình frozen. Không bảo đảm quản lý cây tiến trình ngoại vi không được VNVoice khởi động qua adapter.

Tham khảo tài liệu Microsoft: https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects và https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-assignprocesstojobobject .

## 3. Sửa worker phân vai frozen

`worker_entry.py`, `speaker_diarization.py`, `speaker_probe.py`: executable đóng gói không phải interpreter Python; không truyền `-m`/`-c` cho chính GUI để gọi phân vai/probe. Dùng `--vnvoice-worker speaker` và `speaker_probe` với request.json hợp lệ, dispatch trước Qt. Source dùng đường module hiện có. Probe chỉ import engine, không phải chứng nhận inference. Có test cấu trúc lệnh và dispatcher giả lập frozen; chưa build/chạy binary PyInstaller trên Windows.

## 4. Bằng chứng và giới hạn hiệu năng

- Bài kiểm thử subprocess thật: abrupt exit trong copy, sau publish trước commit, sau commit trước cập nhật settings. Kiểm tra idempotence, không mất nguồn, không dọn target thay thế/đang tham chiếu, xung đột settings, ổ đĩa không khả dụng, phục hồi đích bị mất từ bytes đúng checksum và từ chối nguồn đã đổi.
- Test hợp đồng Job Object giả lập kiểm tra create suspended, attach trước sử dụng và fail-closed. Test hủy subprocess thật trên Linux. Test Windows thực (owner bị kill, worker + descendant phải kết thúc) tự động skip trên nền tảng khác.
- Lượt full đầu phát hiện một hồi quy kiểm tra AST bắt buộc `creationflags` tường minh trong subprocess. Đã sửa lời gọi `managed_popen` thành `subprocess.Popen(..., creationflags=flags, **kwargs)` và mặc định OR `CREATE_NO_WINDOW`. Xem log interim `rc236_hardening_full_tests.txt`. Kết quả chọn lọc sau sửa: `rc236_hardening_selected_tests.txt`. Kết quả full cuối: `rc236_hardening_final_full_tests.txt`.
- **Kết quả cuối: 2.499 passed, 0 failed, 7 skipped, 141,46 giây; exit code 0.** So với bản cập nhật RC236 trước (2.487 passed, 6 skipped), thêm 12 test đạt và một test Windows-only. Biên dịch toàn bộ `src/vnvoice` bằng `compileall` thành công. Môi trường Linux/Python 3.13.5, không có PySide6/Windows Job Object thực/model AI đích. Không có benchmark inference thật của bản cập nhật. Hash được tính trong lượt copy; journal thêm 2 lần ghi intent và đọc checksum ở nhánh recovery bất thường, không khẳng định tăng tốc copy. Job Object tạo overhead khởi chạy nhỏ chưa đo; mục tiêu là tránh tài nguyên bị giữ sau crash, không tăng tốc suy luận thuần. Không dùng số liệu mô phỏng làm benchmark.
- Mô phỏng mất entry sau commit không phải cắt điện vật lý. Dữ liệu gốc giữ nguyên; nếu filesystem/thiết bị lưu trữ mất cả nguồn, journal hoặc DB thì không thể bảo đảm khôi phục. Tệp settings tạm có thể còn sau hard kill nhưng không được dùng làm settings chính. Recovery bất thường của thư viện rất lớn có thể kéo dài thời gian startup; thao tác copy thông thường vẫn chạy worker nền. Bản sao không xác minh được quyền dọn được giữ lại, không tự xóa.

## 5. Nghiệm thu bắt buộc trước khi đóng RC236

1. Windows 11 AMD64, Python 3.11, CPU-only, RAM 16 GiB: `VERIFY.bat`, `VERIFY_GUI.bat`, `VERIFY_DPI.bat` và kiểm tra thao tác thực ở 100/125/150/175/200%. Không có console bất ngờ.
2. Kiểm thử riêng mới trên Windows sau INSTALL: `.venv\Scripts\python.exe -m pytest -q -rs tests/test_rc236_hardening.py tests/test_rc236_completion.py` (từ thư mục VNVoice, đặt `PYTHONPATH` nếu source chưa cài). Bài Job Object thật không được skip; test NTFS với dữ liệu thử riêng, không kill tác vụ của người dùng.
3. `VERIFY_PRODUCTION.bat --output reports\rc236_windows_hardened --tests --models --speech "D:\sample.wav"` với file WAV thật, output chưa tồn tại. Kiểm thử thêm RapidOCR/Preview/Hybrid và library recovery trên máy đích. Smoke không phải đánh giá chất lượng.
4. Benchmark A/B bằng cùng nguồn, SRT chuẩn, model, tham số và cấu hình CPU. Harness `BENCHMARK_SUITE.bat` có `run manifest.json output --target <installed-root>` và `compare <base-suite.json> <candidate-suite.json>` (xem `--help`); đo 3 lần cache lạnh và 3 lần cache nóng có kiểm soát. Báo cáo CER/WER, timing, DER, RTF, peak RAM, cache hit và thời gian nạp model. Benchmark thật không chạy được trong môi trường hiện tại.
5. Build `BUILD_PORTABLE.bat`, chạy exe/worker trong môi trường Windows sạch không mạng với model đã đóng gói. Xác minh entry point speaker, book, dubbing, quyền Job Object và media FFmpeg. Static file inventory không chứng minh inference hoặc portability.

Không công bố RC236 hoàn tất 100% và không chuyển RC237 cho đến khi các cổng nghiệm thu đích được xác nhận. Mã nguồn ZIP này là ứng viên nghiệm thu tiếp theo, không phải Portable Offline đã build.
