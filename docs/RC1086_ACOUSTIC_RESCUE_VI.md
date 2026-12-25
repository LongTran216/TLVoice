# RC1086 – Acoustic Rescue & Timing Integrity (source checkpoint)
Tiếp nối Recovery Quality Gate. **Chưa đạt gate chất lượng; không phát hành
production, không chuyển RC1087.** Mã nguồn đầy đủ để tái hiện và tiếp tục.

## Các thay đổi
- Lượt cứu lời sau deep all-selected: mức gain theo block, giảm nền phổ mềm,
  ngữ cảnh thật 150/500 ms; chỉ dùng lời khớp ở hai lượt có native word
  timing, độ tin cậy và PCM gốc, không tự áp dụng. Nếu lượt đầu thất bại,
  thử chiến lược khác; lượt thứ ba chỉ khi còn ngân sách và khác đầu vào.
- Không gộp các ranh giới vùng được chọn trong deep residual; xử lý lời thiếu
  toàn vùng trước thiếu sát biên. Không thay native timestamp bằng mốc giả.
- Exact digital zero không cấp ASR. Silero trên các view đã xử lý làm bằng
  chứng ưu tiên: không có VAD support thì đánh dấu pending, không kết luận
  vắng lời. VAD có thể bỏ sót; người dùng vẫn giữ vùng cần xử lý. Không
  tăng tổng ngân sách cũ; tối đa 6 lượt/20s mỗi nhóm hoặc 4/12s nếu dùng
  verifier độc lập. Giữ nguyên cơ chế khóa/karaoke và duyệt.
- Đối chiếu nội dung trong cue dùng view gain/giảm nền khi phù hợp trong
  ngân sách đối chứng cũ; checkpoint tách theo chính sách và phiên bản
  thư viện. Không ghi vào cache PCM gốc.
- Cổng kiểm chứng audio sau fitting trước khi reuse/publish; từ chối PCM sai
  định dạng, trống, mất tiếng. Không ép fit trên natural_no_overlap.
- Sửa test contract lịch sử: timeout lock optional không publish, guard
  thay đổi audio vẫn giữ output cũ, mock scene có start, mock dialog
  alternatives; test lỗi fitting chạy strict để thực sự chạm code.
- Benchmark có timing MAE chỉ khi text khớp, số vùng có tham chiếu/khớp text,
  negative controls, CER/WER, false positive và cue vượt vùng. Công cụ
  tạo corpus từ video/SRT local, lỗi nếu tham chiếu chồng nhau, không bỏ
  thầm cue. Không dùng WER phân cách whitespace giả cho tiếng Trung.

## Bằng chứng CPU
Linux Python 3.11.18, Faster-Whisper Tiny INT8, 4 threads; từ cùng fixture
EN 12s tạo 4 biến thể clean/quiet/quiet+noise/tone+noise và 5s đối chứng
không lời: tổng 53s, 12 vùng có lời + 3 vùng không lời. Không phải phim
thực tế, không có nhạc thật; SNR tổng hợp. So với RC1086 Recovery Quality
Gate, một lượt mỗi phương án, không checkpoint.
| Chỉ số | Baseline | Candidate |
|---|---:|---:|
| Có đề xuất / 12 | 7 | 7 |
| Đúng nguyên văn / 12 | 4 | 4 |
| CER | 47.02% | 47.02% |
| WER | 50% | 50% |
| False positive trên 3 vùng âm nền/silence | 0 | 0 |
| Cue vượt vùng | 1 | 0 |
| Thời gian thực thi cộng các clip | 8.98s | 15.76s |
| Start MAE (clean, đúng text) | 360ms | 360ms |
| End MAE (clean, đúng text) | 314ms | 314ms |

Lượt cứu âm học 19 ASR, 0 đề xuất đồng thuận mới. VAD gate loại bỏ lượt
ASR bổ sung trên 3 vùng âm nền. Tốc độ tổng thể **giảm**, không công bố cải
thiện CER/WER hoặc độ chính xác timecode ngoài cue vượt vùng đã loại.
Log noise_RC1086_quality.json và noise_gated.json là phép so sánh cuối,
các log v1/v2 chỉ là lịch sử thử nghiệm. Các gate hiệu năng/chất lượng
vẫn chưa đạt; không dùng ứng viên này thay bản chính thức.
Không có video dài ZH/VI kèm SRT tham chiếu nên chưa đo; không giả lập
dữ liệu ngoại ngữ và ghi là dữ liệu thực.

## Kiểm thử
- Scoped 2129 pass + 33 subtests (trước bổ sung VAD gate cuối).
- 133 targeted pass trước VAD gate; 44 targeted pass sau VAD gate,
  gồm test VAD không hỗ trợ vẫn pending.
- Cùng 48 node lịch sử, chạy trực tiếp pytest cho phép loopback local và
  multiprocessing (HF offline): baseline 29 fail,19 pass; candidate
  17 fail,31 pass. Bốn lỗi trước đây thuộc môi trường wrapper đã qua ở
  baseline. Candidate sửa 12 node; một phần sửa test contract, không phải
  12 lỗi ứng dụng. Còn 17 node fail, danh sách final_recheck.log. Chưa
  chạy lại toàn bộ hơn 9500 test. Không xác nhận R01–R15 hoàn tất.

## Benchmark dài trên Windows
Giải nén riêng, cài đúng runtime đã có. CMD tại root:
```bat
set PYTHONPATH=src
.venv\Scripts\python.exe scripts\make_rc1086_video_corpus.py --video "D:\Test\film.mp4" --srt "D:\Test\reference.srt" --language zh --output "D:\Test\corpus_zh"
.venv\Scripts\python.exe scripts\benchmark_rc1086_selected_corpus.py --manifest "D:\Test\corpus_zh\manifest.json" --model "D:\Models\faster-whisper-medium" --model-size medium --threads 4 --output "D:\Test\candidate_zh.json"
```
Lặp lại với vi, mỗi clip ít nhất ba lượt, cùng model, threads, dữ liệu
và runner trên baseline. WER tiếng Việt ở đây là token tách khoảng trắng,
không phải phân đoạn từ tiếng Việt chuyên dụng. Chỉ dùng SRT nguyên ngữ
do người biết ngôn ngữ kiểm tra và timecode chính xác. Đối với cue chồng
lấn cần chuẩn bị mẫu benchmarking riêng hoặc bộ benchmark tổng thể
VERIFY_RC1086_QUALITY. Dữ liệu nằm trên máy cục bộ. Không kèm model,
runtime hoặc chứng nhận portable Windows 11 trong ZIP này.
