# RC1086 – Bilingual Evidence: checkpoint kiểm định, chưa phát hành

**18.0.268rc1086 · 17/12/2026.** Nền: Evidence Convergence. Không đổi RC, không chứng nhận portable hay R01–R15 đã đạt.

## 1. Luồng thực thi

- Đường kiểm chứng trong câu hiện tại dùng engine độc lập khi model tương thích được cài và được chọn: SenseVoice/Paraformer cho ngôn ngữ được hỗ trợ, Zipformer VI cho tiếng Việt. Không coi hai cấu hình Whisper là hai engine độc lập. Với vùng tranh chấp/thiếu bằng chứng, thay lượt Whisper thứ hai bằng một lượt engine độc lập, nhả lease Whisper trước; nếu engine lỗi không nâng một kết quả yếu thành đã xác minh. Nếu không có engine, tuyến cũ vẫn hoạt động nhưng không nhận danh nghĩa xác minh độc lập.
- Kết quả độc lập phải khớp lõi nội dung Whisper, không chạm biên không đáng tin hoặc có dấu hiệu ảo giác; đề xuất review, không tự ghi đè. Nếu chưa đồng thuận, hiển thị lời gợi ý để nghe và giữ vùng pending. Bảo vệ fingerprint, cue khóa/karaoke, giới hạn tác vụ và dữ liệu nguồn.
- Khôi phục âm học: so sánh hai khoảng nền 400 ms hai đầu; chỉ xem là ứng viên bộ lọc khi phổ/công suất tương đồng và cả hai khoảng không có VAD dương. Bộ lọc Wiener mềm giữ sàn gain 0,20. Không biến VAD âm thành bằng chứng chắc chắn không có lời. Thay view đầu, không tăng số lượt Whisper; chỉ áp dụng tuyến mới cho VI vùng dư toàn phần. Tuyến ZH giữ nguyên vì benchmark đối chứng cho kết quả xấu hơn. Không tuyên bố tách giọng khỏi nhạc thật: nền thử nghiệm chỉ là nền ổn định.
- Căn bắt đầu cue đề xuất vùng dư dựa vào token và hai ước lượng VAD gần nhau (100 ms), chừa 80 ms, chỉ cắt 120–500 ms khi đủ điều kiện, giữ ít nhất 200 ms; không sửa cuối cue hay ép timecode câu cũ. Chưa có ground-truth timing phim nhiễu cho kiểm định native.
- Hỗ trợ cài đặt riêng `zipformer-vi` bằng trình cài ASR hiện có (hoặc import model đã tải), tùy chọn không bắt buộc. `--model all` giữ danh sách engine chính cũ, không tự kéo model mới. UI combo engine kiểm chứng dùng cho phục hồi và kiểm chứng nội dung. Model files: encoder.int8.onnx, decoder.onnx, joiner.int8.onnx, tokens.txt. Nguồn Sherpa: https://k2-fsa.github.io/sherpa/onnx/pretrained_models/zipformer-transducer-models.html . Không chứa model trong ZIP.
- Không thay đổi cơ chế UI chọn riêng vùng nghi thiếu, xử lý theo nhóm, bỏ mục quét thụ động, header trạng thái co giãn từ checkpoint trước.

## 2. Hồi quy

- 9 node lỗi tồn đọng trước đó: giải quyết 3 lỗi logic thực thi về chuyển đại từ khi không đủ căn cứ và nhận diện đoạn tự vấn nhiều câu khi có hai tín hiệu nhận thức nhất quán. 6 hợp đồng test tĩnh được cập nhật theo thiết kế hiện hành (thanh thao tác, thứ tự layout, AI opt-in, controller nhận dạng tại điểm, phạm vi gate, backend dịch được hỗ trợ); không gọi 6 sửa test là 6 lỗi sản phẩm đã sửa.
- Nhóm kiểm tra 93 ca: 93 pass. Toàn bộ nhóm tệp lỗi lịch sử: 82 pass. Kiểm thử mục tiêu độc lập/PCM/installer/review: 59 pass. Scoped regression: 2141 pass, 33 subtests pass, 66,83 giây. Các nhóm có trùng nhau, không cộng kết quả. Log đặt trong reports/rc1086_finalization/.
- Không đồng nghĩa toàn bộ hơn 9500 test đã chạy. Native Sherpa chưa được chứng nhận; không có Windows 11 native, DPI vật lý hay thử nghiệm dài trên RAM 16 GB.

## 3. Benchmark đối chứng DSP thực

Corpus lời đọc thật Google FLEURS (ghi nhận test split, dữ liệu phân phối qua https://huggingface.co/datasets/zohuyhieuzo03/open-asr-leaderboard-vietnamese và https://huggingface.co/datasets/hf-audio/open-asr-leaderboard-multilingual-datasets; công nhận tác giả Google/FLEURS, CC BY 4.0). Manifest nguồn: 40 bản ghi, tổng 471,10 giây, mã băm của tệp gốc và lời tham chiếu; chỉ 8+8 bản ghi được đo đầy đủ bằng Whisper, 192,20 giây audio gốc. Không kèm audio hay weights. Không phải phim.

So sánh cùng Whisper Tiny đa ngôn ngữ INT8 CPU 4 threads, beam=3, cùng audio và đúng 1 lần decode mỗi view; noise liên tục đa tần + gaussian được tạo xác định, SNR -4 dB, dùng hai vùng nền đã biết không có lời, không thử VAD native hay routing production. CER gộp theo khoảng cách chỉnh sửa ký tự, WER dùng từ cách trắng VI; ZH không báo WER khi không có quy chuẩn phân từ. Không chuẩn hóa giản/phồn ngoài normalization của harness; sai biệt được tính là lỗi. Clean mỗi ngôn ngữ đo một lượt và tái dùng làm đối chứng. Nhiễu mỗi view một lượt.

| Chỉ số | Raw | Lọc nền |
|---|---:|---:|
| VI noisy CER | 1789/778 = 229,95% | 1247/778 = 160,28% |
| VI noisy WER | 620/225 = 275,56% | 350/225 = 155,56% |
| ZH noisy CER | 403/315 = 127,94% | 665/315 = 211,11% |
| VI noisy decode tổng | 8,799 s | 5,729 s + 0,646 s tiền xử lý |
| ZH noisy decode tổng | 6,589 s | 7,321 s + 0,645 s tiền xử lý |
| VI clean CER/WER | 30,08% / 54,22% | giữ raw |
| ZH clean CER | 48,25% | giữ raw |

CER/WER có thể trên 100% do chèn lặp và hallucination. Một mẫu VI xấu đi (167 -> 575 lỗi ký tự); không đạt ngưỡng chất lượng thực tế. Giảm lỗi gộp VI là tiềm năng DSP, KHÔNG là kết quả pipeline hoàn chỉnh hay cam kết máy người dùng; ZH xấu đi nên không kích hoạt tuyến DSP mới. Không có MAE timing tiếng Trung/Việt vì dữ liệu chỉ tham chiếu văn bản, không có timestamp lời thoại chính xác. File vi_dsp.json, zh_dsp.json giữ từng ca, hash model, thời gian, output; log bilingual_independent và bilingual_whisper là thử nghiệm dở dang và KHÔNG được tính vào số đo. Benchmark native Sherpa/ONNX bị chặn bởi kiểm soát môi trường do kết nối telemetry Microsoft có thể làm dữ liệu ra ngoài; không tiếp tục, không vượt chặn. Chưa nghiệm thu engine native/offline.

Runner `scripts/benchmark_rc1086_bilingual_whisper.py`: tham số --manifest --model --work --output --limit 8 --language vi/zh, cần WAV chính xác theo hash manifest. Runner kiểm chứng native riêng `scripts/benchmark_rc1086_bilingual_independent.py`: chỉ thử trên môi trường offline đã được kiểm chứng, không cho phép telemetry. Benchmark phim dài dùng `BENCHMARK_SUITE.bat` và `VERIFY_RC1086_QUALITY.bat` theo docs/RC1086_ACCEPTANCE_CLOSURE_VI.md, với video và SRT nguyên ngữ do người kiểm chứng.

## 4. Cổng nghiệm thu

| R | Trạng thái bằng chứng nguồn | Điều kiện còn thiếu |
|---|---|---|
| R01 | đa bằng chứng / test | hiệu chỉnh trên phim thật |
| R02 | triage VAD/PCM / test | precision/recall native |
| R03 | tuyến xử lý âm học có DSP đối chứng | phục hồi phim nhạc nền/tiếng động thật |
| R04 | đối chứng nội dung độc lập tích hợp / mock | CER/WER native 2 engine |
| R05 | lý do và vùng pending / test | đo false positive phim |
| R06 | đổi chiến lược giới hạn / test | đo lợi ích end-to-end |
| R07 | giới hạn decode / thời gian DSP | RTF/peak RAM dài Windows |
| R08 | cache, fingerprint / hồi quy | reuse model thật |
| R09 | vòng đời tác vụ / scoped | Windows fault injection |
| R10 | dừng/khôi phục / scoped | native stop/resume thật |
| R11 | checkpoint / scoped | thực thi dài gián đoạn |
| R12 | review, kết quả pending / test | GUI native/kiểm chứng người dùng |
| R13 | giữ UI đã có | DPI native Windows |
| R14 | 2 benchmark DSP ngắn | phim dài VI/ZH, ground truth timecode, model thực, lặp 3 lần |
| R15 | checkpoint ZIP nguồn, 9 node lỗi đã pass | full suite, lock/runtime kiểm tra Windows, portable sạch offline và tất cả gate trên |

Tên/ý nghĩa R theo tài liệu nhóm R01–R15 sẵn có trong gói; bảng không thay thế cổng chất lượng gốc. Không chuyển RC1087. Không hạ tiêu chí nghiệm thu để phát hành. Cần 1–3 video dài mỗi ngôn ngữ (15–60 phút hoặc hơn) cùng SRT nguyên ngữ tham chiếu chuẩn, có đoạn im lặng, lời nhỏ/ngắn, nhạc, tiếng động, chồng tiếng và cue sai; thử baseline/candidate trên cùng Windows CPU-only và cùng model, 3 lượt.
