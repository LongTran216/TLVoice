# RC1086 – Recovery Quality Gate (18.0.268rc1086)

Ứng viên mã nguồn kế tiếp từ Selected Deep Recovery, giữ nguyên RC1086 và chức năng
chọn vùng nghi thiếu, xử lý hết vùng đã chọn, header responsive và quy trình duyệt.
Không xác nhận production hoặc RC1087.

## Thay đổi thực tế
- Sửa xung đột biến `status` trong coverage_asr khiến callback báo tiến độ bị
  ghi đè bởi trạng thái đối chứng, làm hỏng luồng xử lý cue tiếp theo.
  Bốn ca review routing trước đây lỗi TypeError nay đạt.
- Tái sử dụng giải mã Whisper chính xác trong **cùng một tác vụ all-selected**:
  hash toàn bộ PCM float32 và mọi tham số giải mã, chỉ ngôn ngữ xác định,
  temperature 0, word timestamps, không conditioning/VAD filter; không dùng
  cho đối chứng beam 1. Giữ output tương đối, không dùng lại timecode đã chiếu.
  Từng vùng vẫn vượt qua bộ lọc PCM/timecode/text, không coi cache là bằng
  chứng độc lập, không học hiệu suất chiến lược từ replay. Không cache ngoại lệ,
  đoạn lỗi hoặc chưa hoàn tất. Âm thanh không được lưu vào memo.
- LRU tối đa 48 entries / 2 MiB payload JSON cho một tác vụ, mất khi kết thúc.
  Ngân sách logic vẫn giữ để tránh thay đổi độ phủ; UI phân biệt lượt ngân sách
  với lượt gọi Whisper thực, thời lượng giải mã thực và replay. Không khẳng
  định mọi WAV đều có dữ liệu trùng lặp, hay cache làm tăng độ chính xác.
- Thêm benchmark vùng chọn có tham chiếu (manifest WAV, ngôn ngữ, vùng và
  lời gốc đã xác nhận), báo cáo chi tiết từng vùng CER, WER (không dùng word
  segmentation giả cho tiếng Trung), cue ngoài vùng, hash dữ liệu & model,
  thời gian và lượt ASR. Không gửi âm thanh ra ngoài, sử dụng local model.
- Cập nhật 5 test contract lịch sử: không nhận timestamp word lấn nhau, OCR
  phải đủ overlap, mock word đủ nội dung, lease model giữ lại khi giải mã mới,
  bảo tồn lý do budget cùng bằng chứng đối chứng riêng. Thêm test âm tính
  và test bảo vệ dữ liệu, không hạ ngưỡng nghiệm thu production.

## Benchmark CPU thực sự
Cùng fixture thoại tiếng Anh 12s lặp 20, 60 vùng, 4 threads, Faster-Whisper 1.2.1
Tiny int8, beam 3, chế độ deep; mỗi phương án một lượt. Linux Python 3.11.18.
Các file JSON/log nằm trong reports/rc1086_quality/.

| Chỉ số | RC1086 Selected Deep | RC1086 Quality Gate |
|---|---:|---:|
| Vùng có đề xuất | 52/60 | 52/60 |
| Vùng đúng nguyên văn | 36/60 | 36/60 |
| CER | 18.57% | 18.57% |
| WER | 18.33% | 18.33% |
| Lượt gọi ASR thực | 57 (không memo) | 30 |
| PCM ngữ cảnh đã giải mã | 499.98s | 283.36s |
| Replay chính xác | 0 | 27 |
| Thời gian | 19.981s | 12.084s |
| Peak RSS | 251.09 MiB | 255.59 MiB |

Giảm thời gian 39.5%, gọi model 47.4%; giới hạn quan trọng: dữ liệu lặp
thuận lợi cho cache, không phải đo phim đời thật. 88 khoảng còn thiếu phủ,
87.4s gồm khoảng đệm, không phải kết luận mất 87.4s lời nói. Một lượt
fixture không lặp: 3/3 vùng có đề xuất, 2/3 đúng, CER 9.52%, WER
8.33%, 4 model calls, 0 replay; không có số liệu đối chứng trên corpus
ZH/VI, không xác nhận accuracy tăng. Không tự áp dụng đề xuất.

## Kiểm thử
- 2120 ca + 33 subtests scoped đạt; 39 ca targeted đạt; 26 ca contract
  liên quan đạt; 7 ca memo/corpus đạt (có giao nhau, không cộng tổng).
- Chạy lại chính 48 node từng thất bại của bản trước: baseline 42 fail,
  6 pass; candidate 33 fail, 15 pass. Bốn lỗi callback thực tế + năm
  contract cũ sửa; 33 node còn lỗi. Một số lỗi test loopback do chủ động
  chặn socket internet; wrapper cũng tác động multiprocessing spawn.
  Còn nhóm lỗi không phải môi trường, chưa xác định/sửa toàn bộ; log đầy đủ.
- Chưa chạy lại trọn bộ hơn 9500 ca lần này. Không suy diễn 2120 ca đạt
  thành toàn bộ bộ test đạt. DPI/resize đã có bằng chứng Qt offscreen gói
  trước, không chạy Windows vật lý trong môi trường Linux này.
- Model Tiny có sẵn trong môi trường thử nghiệm, không đóng gói weights
  hay Python runtime. Không có dữ liệu phim 58 phút hoặc corpus VI/ZH
  được người dùng gán nhãn. Không có nghiệm thu CPU Windows 11 RAM16GB
  hoặc gói portable clean-machine offline. R01–R15 vẫn mở cổng nghiệm thu.

## Chạy benchmark vùng chọn ở máy đích
Từ thư mục mã nguồn, dùng Python 3.11 trong venv có cài phụ thuộc theo
hướng dẫn hiện hữu. Lệnh CMD:
```bat
set PYTHONPATH=src
.venv\Scripts\python.exe scripts\benchmark_rc1086_selected_corpus.py --manifest examples\rc1086_selected_fixture.json --model "D:\models\faster-whisper-tiny" --model-size tiny --threads 4 --output selected_result.json
```
Sao chép manifest sang thư mục dữ liệu, điền path WAV cục bộ, language zh/vi/en,
vùng không chồng lấn 100–25000ms, lời thoại nguyên gốc đã kiểm tra. So sánh
hai phiên bản trên cùng PCM, model, threads; copy script sang baseline nếu
chưa có runner, chạy mỗi bản trong venv tương ứng. Không dùng tốc độ trên
fixture lặp làm tiêu chí release. Cần tiếp tục quy trình VERIFY_RC1086_FULL
và VERIFY_RC1086_QUALITY đã mô tả trong tài liệu acceptance closure.
