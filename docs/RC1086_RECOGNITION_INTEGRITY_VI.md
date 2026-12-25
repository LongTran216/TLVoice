# RC1086 – Recognition Integrity & Coherent Background (source checkpoint)
**18.0.268rc1086, 17/12/2026.** Tiếp tục từ Bilingual Evidence. Không đổi phiên bản thành RC1087/RC1807, không phải gói phát hành/portable chứng nhận. R01–R15 chưa đóng.

## 1. Thay đổi thực thi
- Khử nền tuần hoàn có tính dự đoán: lấy hai đoạn PCM nguồn 400 ms ngoài mục tiêu (tối đa 3 giây), tìm tối đa bốn đỉnh phổ 100–5500 Hz, khớp tần số độc lập (chênh tối đa 0,15 Hz), biên độ/pha tuyệt đối ở hai phía. Chỉ trừ 90% thành phần ổn định suy ra từ hai phía, không fit tín hiệu lời thoại trong vùng. Kiểm tra phần dư, clipping, mức điện năng và đồng thuận phổ; yêu cầu cả hai đoạn nền không có VAD dương. Không suy diễn VAD âm là im lặng. Khi không đạt thì quay trở về xử lý Wiener/raw/quiet_gain hiện có. Không tăng lượt ASR. Chỉ dùng tuyến VI đã giới hạn ở checkpoint trước, vì chưa có CER mới tiếng Trung.
- Chặn luồng nhận dạng lặp kéo dài: ít nhất 7 lần một token liên tiếp hoặc 5 chu kỳ cụm (tối đa 16 đơn vị, có phân tách chữ Hán không cách trắng). Giữ cả dấu tiếng Việt và số trong token. Kiểm tra kết quả ASR nghi vấn, review trong cue, điều kiện đồng thuận, đề xuất khôi phục PCM và engine độc lập. Phát hiện chu kỳ qua ít nhất ba đoạn ASR sát nhau trong cùng batch (không nối qua khoảng lớn). Ca lặp thật có thể bị giữ để nghe; không xóa/sửa phụ đề nguồn. Không tuyên bố loop là im lặng; mục tiêu giữ pending, không ghi stop/resume sai. Báo cáo số lần giữ lại và không lưu kết quả độc lập không đáng tin thành bằng chứng hoàn tất.
- Tách giai đoạn kiểm tra VAD của Zipformer VI trước khi nạp model độc lập cho các vùng không đạt điều kiện. Vẫn bảo toàn engine cũ và giới hạn tài nguyên, không thêm tải model bắt buộc. Khóa phiên bản cache độc lập, evidence review, stop/context resume được đổi để tránh dùng receipt cũ trái với policy mới; raw cache có thể được tái dùng nhưng kết quả được chặn lại.
- Căn bắt đầu vùng nhiễu: giữ quy tắc đồng thuận token + hai ước lượng VAD, khoảng đệm, giới hạn trim; thêm chống timestamp boolean/NaN/inf, đảo thứ tự, span chồng lấn hay sai hình học. Không ép cuối cue theo token start, chưa có benchmark MAE timecode thực.
- Gate nghiệm thu quality yêu cầu video dài từ 15 phút cho cả ZH và VI, có video thực và tiếng (không chỉ WAV/ảnh bìa), speech recognition, khai báo reference_verified=true và reference_origin mô tả nguồn người kiểm chứng. Giữ gate tối thiểu 3 nguồn khác nhau, lặp 3 lượt và ngưỡng chất lượng/hiệu năng cũ. Không thể dùng corpus lời đọc ngắn để vượt gate. Khai báo tham chiếu là lời xác nhận của người chuẩn bị dữ liệu, không phải xác minh độc lập nội dung.

## 2. Benchmark tín hiệu có ground truth
Script benchmark_rc1086_coherent_background.py. 4 khoảng âm thanh fixture tiếng Anh đi kèm dự án, 3 mức âm lượng (12 phép đo), thêm nền có 3 tần số ổn định 330/660/990 Hz. SNR tính trên chênh lệch waveform với tín hiệu gốc sạch; không tính CER/WER. Có chính xác nguồn nền hai phía ở fixture. Không phải nhạc phim hoặc nhiễu thay đổi.

| Trung bình 12 ca | Gốc | Wiener nền cũ | Khử nền đồng pha mới |
|---|---:|---:|---:|
| SNR dB | -8,26 | 4,93 | 11,74 |
| Thời gian tiền xử lý/case | — | 3,23 ms | 7,17 ms |

Tăng 6,81 dB so với tuyến Wiener trong bộ fixture thiết kế cho nền ổn định; 12/12 ca tốt hơn Wiener. Mỗi phép thời gian là trung vị 3 lượt sau warm-up, không phải RTF ASR, phụ thuộc máy. Không có benchmark lời thoại bi che bởi nhạc phim thực hoặc CER native sau thay đổi này.

## 3. Phát lại kết quả model thật từ checkpoint trước
Script benchmark_rc1086_loop_replay.py; đầu vào JSON 16 bản ghi FLEURS thật ngắn đã đo trước (8 VI + 8 ZH); không chạy ASR mới, không tải dữ liệu/model. Với full-window hypothesis, nếu phát hiện loop thì ghi deferred, tính toàn bộ reference là lỗi xóa khi mô phỏng abstention. Tập này đã được dùng để định hướng thiết kế, không phải holdout. Không khẳng định toàn bộ pipeline sẽ thu được cùng giá trị bởi ranh giới cue và cách chia nhóm có thể khác.

| Điều kiện | Phát hiện loop / 8 | CER trước | CER mô phỏng nếu để trống vùng pending |
|---|---:|---:|---:|
| VI sạch raw | 0 | 30,08% | 30,08% |
| ZH sạch raw | 0 | 48,25% | 48,25% |
| VI nhiễu raw | 4 | 229,95% | 91,65% |
| ZH nhiễu raw | 4 | 127,94% | 91,75% |
| VI nhiễu Wiener từ checkpoint | 2 | 160,28% | 77,89% |
| ZH nhiễu Wiener từ checkpoint (tuyến này bị loại) | 3 | 211,11% | 81,90% |

WER VI nhiễu raw 275,56% -> 100,89% với abstention; Wiener 155,56% -> 89,33%. Mẫu bị giữ không được phục hồi thêm lời thoại; CER thấp hơn vì tránh chèn lặp, không phải cải thiện model. Vẫn có sai nghiêm trọng không lặp; 16 mẫu sạch không đủ đo tỷ lệ false positive. Dữ liệu chi tiết tại reports/rc1086_integrity/loop_replay.json.

## 4. Kiểm thử
- 208 unittest pass trên Linux/Python 3.12, gồm test mới và nhóm cũ liên quan phụ đề, hồi quy, quản lý tác vụ, điều phối và source mock. Các nhóm 83 và 125 là thành phần của lần chạy 208, không cộng thêm.
- AST parse 2012 file Python không lỗi. Thử ffprobe với fixture MP4 (true) và WAV (false).
- 9 lỗi hồi quy và 2141 pass + 33 subtests của checkpoint trước giữ nguyên báo cáo lịch sử; **không phải** kết quả của mã mới. Môi trường hiện không còn pytest/PySide6/Faster-Whisper/native Sherpa và dữ liệu benchmark cũ (chỉ còn archive report). Không rerun full suite hay model; không bỏ hạn chế telemetry từ checkpoint trước.
- Package source giữ uv.lock cũ, không xác nhận lock/runtime Windows đã được nghiệm thu. Không chứa model weights/runtime. Không phát hành RC1087.

## 5. Nghiệm thu và cách chạy trên máy đích
Giải nén vào thư mục riêng. Giữ nguyên dữ liệu dự án. Sau khi cài runtime/model đúng với setup hiện có:
```bat
VERIFY_RC1086.bat
VERIFY_RC1086_FULL.bat --models --speech "D:\Test\speech.wav" --model medium
BENCHMARK_SUITE.bat preflight "D:\Test\corpus.json"
VERIFY_RC1086_QUALITY.bat --baseline "D:\tool\RC1085\VNVoice" --manifest "D:\Test\corpus.json"
```
Template examples/rc1086_corpus_template.json có reference_verified=false theo mặc định; chỉ đổi thành true khi người chuẩn bị đã xác minh lời và mốc tham chiếu. Thử native trên máy Windows offline đã được kiểm chứng, không gửi media qua mạng. Không có quyền triển khai vào máy người dùng từ môi trường phát triển này.

| Nhóm R | Kết quả bước này | Còn mở |
|---|---|---|
| R01–R02 | Bằng chứng chu kỳ + phase + PCM/VAD và test | thống nhất/hiệu chỉnh bằng chứng trên corpus thật |
| R03–R06 | Thực thi khử chu kỳ, rule giữ pending, chiến lược thay view, test | recall, CER/WER 2 engine trên video nhạc/nhiễu thật |
| R07–R08 | Không thêm ASR, đo chi phí DSP, epoch receipt | RTF/RAM dài và cache reuse trên máy đích |
| R09–R11 | Hợp đồng pending và stop/resume, kiểm thử task lifecycle | end-to-end worker, cancel/fault injection Windows |
| R12–R13 | Hiển thị số đề xuất giữ lại và lượt view đồng pha | GUI Windows, DPI vật lý |
| R14 | Replay và SNR, gate video dài ZH/VI | benchmark native dài và sai số timecode có tham chiếu |
| R15 | Hồi quy chọn lọc và ZIP source | toàn bộ suite, acceptance Windows/portable và tất cả gate |

Giữ RC1086 khi các cổng chưa đạt. Không dùng SNR/replay thay cho chất lượng phục hồi thật.
