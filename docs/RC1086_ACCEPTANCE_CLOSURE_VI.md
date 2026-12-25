# RC1086 – Khép kín kiểm tra nguồn và đường nghiệm thu đích
**18.0.268rc1086, ứng viên mã nguồn tiếp tục từ Recheck. Không phải RC1087 hoặc Portable Offline đã chứng nhận.**

## Phạm vi được triển khai
1. Bảo vệ bằng chứng nội dung: dữ liệu segment/score/word container sai dạng dẫn tới unknown, không làm vỡ pipeline. Iterator được dùng đúng một lần trước đối chiếu PCM; không bỏ qua guard digital zero. Spans không iterable không được coi là bằng chứng âm học. Không thay đổi chính sách hai view/cùng model, khóa, bản dịch hoặc giới hạn nhóm.
2. Tối ưu độ phủ: SpeechIntervalIndex.covered_ms dùng prefix integral + bisection, không còn cấp phát danh sách tất cả khoảng giao nhau cho mỗi cue. Khởi tạo prefix lazily để timeline chỉ vẽ không tăng chi phí. Dùng ở hai đường acoustic density và content planning. Benchmark A/B giữ hash đầu ra giống nhau; dữ liệu stress là tổng hợp, không phải đo model.
3. VERIFY_RC1086.bat thực thi cả within-cue, nhóm closure và các nhóm lịch sử; không còn yêu cầu đối chứng RC1085 cho source-only. Nếu chỉ định --baseline, benchmark cặp bắt buộc đạt. Kiểm thử có assertion, profile riêng theo nhóm, log chạy, timeout, báo cáo trạng thái nguyên tử; kết quả mô phỏng candidate chạy riêng. Không tự chứng nhận production.
4. Bộ cài offline và builder không tự tạo/thay đổi dependency lock. Existing stale lock sẽ báo lỗi, người phát triển phải chủ động tạo lại ở môi trường Windows kết nối mạng bằng -RefreshLock; build luôn --locked. VERIFY_RC1086_FULL.bat kiểm tra lock. ZIP này vẫn chưa có lock, vì không có Python 3.11 / resolver Windows trong môi trường kiểm tra; không tạo lock giả. Không chạy uv sync trần và không bỏ các extra đã được hỗ trợ.
5. Sửa thiếu tùy chọn rescan_gaps trong manifest benchmark suite. Thêm VERIFY_RC1086_QUALITY.bat dùng cùng harness, manifest và model trên mỗi nguồn, kiểm tra fingerprint cả hai bản trước/sau, reference, 3 lần lặp trở lên, báo cáo quality/cost thực tế. Chặn Linux hoặc Python sai phiên bản. Không gửi media lên mạng.
6. Không thay engine, không tải model mới, không thay UI và không sửa cấu trúc dự án. Giai đoạn hợp nhất kiến trúc tiếp theo vẫn chưa mở.

## Lệnh trên Windows đích
Mở CMD trong thư mục VNVoice đã giải nén riêng, không ghi đè runtime/bản đang hoạt động. Giữ dữ liệu dự án và thư viện giọng. Nếu chưa có uv.lock, tạo một lần bằng INSTALL.bat trên máy được kết nối (Python 3.11/Windows x64). Giữ nguyên lock và ghi nhận hash; không -RefreshLock trong offline. Nếu import model hiện có, kiểm tra lại đường dẫn, không cần tải model khác.
```bat
INSTALL.bat
VERIFY_RC1086.bat
VERIFY_RC1086_FULL.bat --models --speech "D:\Test\speech.wav" --model medium
```
Nếu có baseline RC1085 source nguyên vẹn (không phải RECHECK):
```bat
VERIFY_RC1086.bat --baseline "D:\tool\RC1085\VNVoice"
```
Source gate cho biết source_passed, không phải full regression. FULL cần --models và WAV thoại thực; nếu không sẽ không có đầy đủ bằng chứng. Chọn model đã cài, không cố định medium nếu máy không đáp ứng.

### Benchmark model thật
Chép examples/rc1086_corpus_template.json sang thư mục test, sửa đường dẫn các video + SRT nguyên ngữ do người biết ngôn ngữ xác nhận. Ví dụ tối thiểu 3 nguồn khác nhau, 3 lần lặp; nghiệm thu nâng cấp toàn diện cần corpus lớn hơn gồm VI/ZH/EN, nhiễu, giọng nhỏ, nhạc, chồng tiếng, thiếu trong và ngoài cue, video dài. Không sử dụng template đường dẫn trống làm corpus đã có. Cả baseline và candidate phải có .venv cài đặt, model weights giống nhau, CPU/threads/FFmpeg/profile tương đương.
```bat
BENCHMARK_SUITE.bat preflight "D:\Test\corpus.json"
VERIFY_RC1086_QUALITY.bat --baseline "D:\tool\RC1085\VNVoice" --manifest "D:\Test\corpus.json"
```
Đọc quality_acceptance.json và comparison.json. passed_for_review không tự động bằng release. Strict gate hiện có yêu cầu các clip lặp, chất lượng không suy giảm, speedup >=1,10 từng clip và giới hạn RAM tăng thêm <=256MiB; không tự nới tiêu chí để pass. Nếu kết quả không đạt, đo nguyên nhân thay vì kết luận tăng tốc.

### Build Portable
Chỉ trên Windows, sau khi lock được tạo và kiểm định.
```bat
BUILD_PORTABLE.bat -OfflineBuild -SkipModelDownload
VERIFY_PORTABLE_RUNTIME.bat --help
```
Dùng VERIFY_PORTABLE_RUNTIME với đường dẫn bundle, speech WAV, output và model đã cài. Thử trên máy Windows sạch đã ngắt mạng; xác minh GUI, không mở console, Unicode, DPI vật lý, toàn bộ engine công bố. Dữ liệu chẩn đoán hiện có không thay cho kiểm thử thực máy.
Lưu ý script BUILD_PORTABLE_OFFLINE_12_3.ps1 cũ chỉ copy môi trường, không phải gói portable sạch có chứng nhận.

## R01–R15 theo trạng thái hiện tại
| Yêu cầu | Bằng chứng tại nguồn | Cổng còn thiếu |
|---|---|---|
| R01–R02 đa bằng chứng | triage, VAD phạm vi, PCM guard, kiểm thử | hiệu chỉnh corpus/model thật |
| R03–R06 phục hồi, nội dung, nguyên nhân, chiến lược | các test gần nhất + khóa và unknown | ASR thực đa loại âm thanh và lợi ích chiến lược |
| R07–R08 tài nguyên/cache | ngân sách cũ, prefix parity, kiểm thử cache | RTF/RAM trên máy đích, reuse với model |
| R09–R11 điều phối/dừng/resume | worker và checkpoint hiện hữu, hồi quy chọn lọc | Windows native timeout, fault injection và full regression |
| R12–R13 kết quả/UX | trạng thái, preset, phiếu kiểm tra nguồn | GUI, DPI, workflow thật |
| R14 benchmark | scripted + planning parity và lệnh corpus | CER/WER/RTF thật, đo lỗi omission/timing |
| R15 release | source gate và chặn lock sai | lock đúng, full regression, package + clean Windows offline |

Không đánh dấu R01–R15 đã xong, không chuyển RC1087 khi các cổng còn BLOCKED. Báo cáo cụ thể tại reports/rc1086_closure_candidate.
