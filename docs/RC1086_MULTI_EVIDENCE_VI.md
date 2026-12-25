# RC1086 – Multi-Evidence Recognition Intelligence (ứng viên mã nguồn)

Phiên bản `18.0.268rc1086`, phát triển từ đúng RC1085 ZIP người dùng cung cấp.
**Trạng thái: chưa chứng nhận production hoặc Portable Offline. Không chuyển RC1087.**

## Vấn đề trực tiếp và sửa đổi

- Preset ưu tiên chính xác không còn tự ép ngôn ngữ nguồn thành zh. Giữ nguyên ngôn ngữ mà người dùng chọn.
- ASR high-recall/adaptive: bổ sung chọn câu có bằng chứng kết hợp điểm ASR vừa yếu và từ có xác suất thấp, hoặc dấu hiệu bất thường văn bản/ngôn ngữ. Dùng cùng hàng đợi, giới hạn CPU/giải mã/cache và quy tắc bảo vệ đầu ra đang có. Câu có giả thuyết khác chữ được ghi vào danh sách chưa xác minh, không tự thay chữ.
- Hoàn thiện phụ đề: ưu tiên câu có cửa sổ nghi vấn từ ASR khớp chính xác snapshot và cảnh báo văn bản; VAD chỉ quét vùng thiếu không được dùng như bằng chứng âm học toàn nguồn. Pipeline tự quét toàn nguồn trước nếu cần; thu thập tập trung chỉ thay bản đồ trước khi đóng băng lịch, không thay lịch đã chạy.
- Nhận dạng lại tại câu, kiểm chứng toàn bộ và kiểm chứng ưu tiên dùng chung worker. Nếu lần đầu trùng chữ gốc thì không giải mã bổ sung; nếu khác hoặc rỗng thì thử cấu hình beam/patience khác. Chỉ đề xuất sửa khi hai cấu hình cùng model đồng thuận; nếu đối chứng mâu thuẫn thì giữ nguyên và đánh dấu thiếu bằng chứng. Đây không phải hai model độc lập.
- Đối chiếu kết quả trên PCM nguyên gốc: loại giả thuyết có từ (hoặc đoạn nếu không có mốc từ) nằm hoàn toàn trong PCM bằng 0. Không dùng ngưỡng RMS để loại giọng nhỏ. PCM khác 0 không chứng minh đúng chữ.
- Mỗi nhóm tối đa 32 câu hoặc 120 giây âm thanh đưa vào decoder (tính cả dự phòng lượt đối chứng). Tối đa 3 nhóm tự động mỗi phiên như trước. Đối chứng chỉ chạy khi có ích; cache theo PCM, model, tùy chọn và ngôn ngữ. Không dùng cache kết quả rỗng cho đường kiểm chứng mới.
- Hợp nhất đường duyệt, giữ nguyên timecode, vai, karaoke và khóa. Mọi đề xuất vẫn cần người dùng duyệt; không tự xuất. Nút Hoàn thiện thông minh hiển thị trực tiếp; báo cáo dùng xuống dòng đúng. Khi chạy lại thủ công tại một câu đã đối chứng, dùng cùng quy trình xác nhận.
- Đổi epoch cache xác nhận phụ đề để tránh coi receipt cũ (trước quy tắc hai lượt) là bằng chứng mới. Không xóa dữ liệu dự án hoặc model. Checkpoint giải mã chính xác còn hợp lệ vẫn được sử dụng theo cơ chế hiện có.

## R01–R15

| Mã | Phạm vi đã thực hiện | Giới hạn |
|---|---|---|
| R01 | Hàm triage, quyết định đối chứng chung; tích hợp hợp đồng hiện có | Chưa có schema thống nhất cho mọi engine |
| R02 | ASR/word confidence, VAD theo phạm vi, PCM theo cue và timecode, guidance snapshot | Chưa hiệu chỉnh bằng dữ liệu đa ngôn ngữ |
| R03 | Bổ sung quét toàn nguồn trước phục hồi khi cần; giữ hàng đợi phục hồi RC1085 | Chưa đo recall với model thật |
| R04 | Lựa chọn câu nghi sai kể cả đã có cue; hai lượt khi nội dung khác | Mô hình tự tin sai vẫn có thể không bị phát hiện |
| R05 | Phân biệt cảnh báo văn bản/ASR, thiếu bản đồ, zero PCM, khác chữ, chưa đủ bằng chứng | Chưa phân loại đầy đủ nhạc, chồng tiếng, nhiễu |
| R06 | Đối chứng theo nhu cầu, tuyến chiến lược âm học hiện hữu | Chưa chứng minh tối ưu chiến lược trên corpus thật |
| R07 | Ngân sách decode 120s/nhóm gồm đối chứng; điều phối hiện có | Chưa đo RAM/RTF trên máy đích |
| R08 | Cache chính xác cho hai cấu hình; không cache rỗng mới; test reuse | Chưa benchmark cache hit với model thật |
| R09 | Chung worker câu hiện có/nhận dạng lại/ưu tiên/toàn bộ; giữ point vùng trống và gap engine hiện có | Chưa hợp nhất mọi kiểu adapter ASR |
| R10 | Đo số lượt, cache, PCM bằng 0, kết quả match/change/unknown | Chưa chứng minh cải thiện chất lượng thật |
| R11 | Giữ checkpoint, vô hiệu receipt cũ, kiểm thử cache và hồi quy | Chưa thử mất điện và cancel model native ở Windows |
| R12 | Giữ danh sách rủi ro, vùng còn nghi vấn, unknown và trạng thái cần duyệt | Chưa duyệt UI Windows |
| R13 | Preset giữ ngôn ngữ, nút Hoàn thiện thông minh nổi bật, báo cáo rõ hơn | Chưa nghiệm thu Qt/DPI |
| R14 | Benchmark đối chứng RC1085/RC1086 dùng WAV + SRT có sẵn, decoder kịch bản; cung cấp lệnh benchmark model thật | Chưa có CER/WER/RTF bằng model thật |
| R15 | Source gate, hồi quy unittest, syntax, ZIP mã nguồn | Full pytest/Windows/portable chưa đạt điều kiện môi trường |

Không đánh dấu toàn bộ R01–R15 hoàn thiện. Cần tiếp tục nghiệm thu ngay trong RC1086.

## Kết quả môi trường hiện tại

- 20 nhóm unittest: 468 lượt thực thi đạt (có test thuộc nhiều nhóm), gồm 15 test mới. 1.975 tệp Python được kiểm tra cú pháp, không lỗi.
- Benchmark quyết định trên WAV `tests/media/rc52/narration.wav` và SRT đi kèm. Kịch bản ba câu: một câu đúng, một câu cần sửa, một câu có giả thuyết sai. Giả lập người dùng chấp nhận mọi đề xuất. RC1085 đưa một đề xuất sai, RC1086 giữ câu mâu thuẫn, vẫn đưa đề xuất đúng.
- Trong kịch bản cố định: CER 7,14% → 0%; WER 8,33% → 0%; 3 → 5 lần giải mã; 39.984 → 72.608 mẫu decoder. Đây **không phải** độ chính xác ASR thật; chi phí mẫu tăng 81,6% trong kịch bản. Không cam kết tăng tốc hay tăng chất lượng thật từ phép thử này.
- Target probe: Linux/Python 3.12, thiếu PySide6, pytest, soundfile và model; Windows, native engine, full regression, DPI chưa đạt. Không có chứng nhận production.
- Báo cáo: `reports/rc1086_source_gate/acceptance.json`, `controlled_benchmark.json`, `reports/rc1086_target_attempt/acceptance.json`.

## Sử dụng và nghiệm thu

Giải nén sang thư mục riêng, giữ dữ liệu dự án và RC1085 đang hoạt động để đối chiếu. Không ghi đè runtime đang hoạt động. Đây là ZIP mã nguồn đầy đủ, không bao gồm model hoặc runtime portable.
Dùng INSTALL.bat nếu chưa có môi trường phù hợp với thư mục mới, START_VNVOICE.vbs để khởi động không console. Không cần tải model mới nếu đã có model hiện dùng và được cấu hình hợp lệ.

Kiểm thử source có RC1085 đối chứng:
```bat
VERIFY_RC1086.bat --baseline "D:\tool\RC1085\VNVoice"
```

Sau khi có môi trường Windows 11/Python 3.11 và model hiện có:
```bat
VERIFY_RC1086_FULL.bat --models --speech "D:\Test\speech.wav" --model medium
```

Benchmark nhận dạng thực, dùng đúng video, SRT nguyên ngữ được nghe kiểm tra, model và cấu hình trên cả hai bản. Trên RC1085 chạy script giống bên dưới với môi trường RC1085; trên RC1086 dùng:
```bat
BENCHMARK_RC1086.bat run "D:\Test\video.mp4" "D:\Test\reference.srt" "D:\Test\rc1086.json" --model medium --language zh --mode adaptive --alignment precise --recall --rescan-gaps
BENCHMARK_RC1086.bat compare "D:\Test\rc1085.json" "D:\Test\rc1086.json"
```
Chọn ngôn ngữ thật (ví dụ zh/vi/en), không mặc định zh cho video khác tiếng. Phải đo thêm bộ video có lời bị thiếu và sai, nhạc nền, câu ngắn, người nói chồng nhau; kiểm tra CER/WER, timecode, số cue bỏ sót, RAM, thời gian, khả năng resume. Chỉ chốt RC1086 khi các yêu cầu đã đạt và không có hồi quy nghiêm trọng.

## Gợi ý quy trình thử trên ứng dụng

1. Chọn video, ngôn ngữ gốc, Whisper hiện có (medium nếu phù hợp CPU/RAM).
2. Chọn Cân bằng/Thông minh hoặc Ưu tiên chính xác nếu thời gian cho phép. Nhận dạng trước khi dịch và lồng tiếng.
3. Mở Hoàn thiện phụ đề → Hoàn thiện thông minh. Duyệt các đề xuất, không chọn tất cả nếu vẫn chưa nghe đối chứng.
4. Những vùng chưa đủ bằng chứng: sử dụng danh sách câu cần nghe, chọn một hoặc nhiều câu để kiểm chứng lại; xem timecode riêng nếu chữ khớp nhưng mốc sai.
5. Không dùng việc mọi vùng đã được thử, hoặc 100% tiến trình, làm bằng chứng mọi lời thoại đã đúng.

## Vòng hoàn thiện tiếp theo
- Nối phân đoạn chữ Hán không tạo khoảng trắng giả; giữ biên số và Latin.
- Không đối chứng lần hai vùng PCM bằng 0; giữ trạng thái chưa đủ bằng chứng.
- Báo cáo mới: reports/rc1086_continuation_gate.

### Tiếp tục RC1086 — kiểm chứng ngữ cảnh
- Khi giả thuyết đầu có bằng chứng trong cue, lượt xác nhận chỉ giải mã lõi cue; nếu giả thuyết đầu rỗng, giữ ngữ cảnh đầy đủ. Vẫn yêu cầu đồng thuận, không tự ghi đè.
- Sửa fixture RC593 thiếu probability và PCM giả toàn zero; không nới kiểm tra bằng chứng production. Cập nhật test RC650 theo nút scan_full đã có.
- 220 test chọn lọc đạt. Kịch bản mock: 25.920 → 20.320 mẫu, giảm 21,60%; không phải benchmark tốc độ/model thật. Chưa chứng nhận production.

### Kiểm tra độ bao phủ bên trong cue
- Bổ sung ưu tiên câu có mật độ chữ thấp tương đối so với median của ít nhất 5 câu có hoạt động VAD đủ dài. Chỉ dùng bản đồ toàn nguồn hợp lệ; không suy luận thiếu chữ từ VAD đơn lẻ. Không sửa chữ tự động, không bỏ qua khóa/ledger, không tăng ngân sách nhóm.
- Báo cáo `reports/rc1086_within_cue/acceptance.json`: 314 test pytest và 13 subtest đạt; chưa nghiệm thu model thật, Windows hay toàn bộ R01–R15.

### Vòng triển khai lộ trình nghiệm thu
Tiếp tục RC1086 từ Recheck, không đổi phiên bản: tối ưu tính độ phủ theo prefix integral, bảo vệ dữ liệu lỗi và iterator PCM, bao phủ within-cue trong source gate; chặn thay lock khi offline, bổ sung rescan_gaps và đường benchmark cặp có provenance nguồn. Chi tiết và các cổng BLOCKED: docs/RC1086_ACCEPTANCE_CLOSURE_VI.md. Đây là ứng viên source, không chứng nhận sản phẩm cuối.
