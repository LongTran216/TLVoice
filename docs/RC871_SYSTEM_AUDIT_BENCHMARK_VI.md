# RC871 – System Audit & Benchmark Readiness

## Phạm vi
RC870 là baseline. RC871 mở rộng bộ benchmark hiện có, không thay engine nhận dạng, không thêm model. Mục tiêu: nhận diện chi phí thực tế trước khi tái cấu trúc. Đây là bước chuẩn bị benchmark, không phải chứng nhận Production.

## Bản đồ luồng nhận dạng đã rà soát
| Thành phần | Vai trò | Quyết định |
|---|---|---|
| subtitle_ai.transcribe_video | Điều phối nguồn PCM, model, VAD, ASR, phục hồi, căn chỉnh | Giữ entrypoint; tách trách nhiệm theo dữ liệu đo |
| recognition_director.build_plan | Chọn chế độ và policy audit/selective | Giữ, tránh policy thứ hai |
| speech_map_cache.scan_cached | Bản đồ VAD có nhận dạng nguồn và cache | Tái sử dụng |
| adaptive_asr.retry_segments | Đối chứng câu yếu ngoài lean_recovery | So sánh với đường coverage trước khi hợp nhất |
| asr_recovery.recover_gaps | Phục hồi khi không bật recall | Không chạy song song vô điều kiện với coverage |
| coverage_asr.audit_coverage | Phủ lời, đối chứng theo recall | Đo chi phí theo vùng và số ứng viên |
| inference_director / unified_verification | Ngân sách và chọn vùng kiểm chứng | Giữ chính sách hiện có, đo các đường còn chưa dùng ngân sách chung |
| speech_boundary_precision / final_timing_audit | Hiệu chỉnh và kiểm tra biên | Phân biệt sửa thật với cảnh báo |
| ctc_alignment / recall_alignment / omission_recovery | Căn chỉnh, phục hồi tiếng Trung | Kiểm thử trước khi mở rộng ngôn ngữ |
| acceptance_suite / benchmark_gate | Đối chứng A/B, tiêu chí chất lượng | Mở rộng trực tiếp, không tạo suite thứ hai |

Nhận định từ code: retry_segments và recover_gaps chỉ chạy theo điều kiện; recall audit là một nhánh khác, không thể kết luận cả ba luôn chạy tuần tự. Cần đo theo từng profile. Cache VAD và ASR có chính sách riêng; cold benchmark không đại diện cho Resume. CTC phục hồi tiếng Trung có nhánh unsupported_language. Chưa có bằng chứng xóa module cũ an toàn, vì vậy RC871 không xóa chúng. Không thay đổi Preview/TTS/diarization.

## Chuẩn bị dữ liệu thật
Tạo manifest theo examples/recognition_suite_demo.json. Đường dẫn media và SRT tính từ thư mục manifest. Dùng ít nhất 3 nguồn thật khác nhau: hội thoại rõ, nhạc nền, lời yếu/nhiều nhân vật; thêm tiếng Việt/Trung/Anh và ca nhạc khi phù hợp. SRT được nghe và căn thủ công, độc lập với kết quả ASR. Mỗi nguồn 3 lần lặp, cùng cấu hình/model, cùng máy, đóng các tác vụ nền. Không dùng dữ liệu tự sinh làm bằng chứng chất lượng ASR.

## Chạy trên Windows 11
Từ thư mục RC871 đã cài đặt, dùng cùng bộ chấm điểm RC871 cho cả hai target. Mỗi thư mục kết quả phải mới. Các đường dẫn sau là ví dụ, thay bằng đường dẫn thực.

```bat
BENCHMARK_SUITE.bat preflight "D:\VNVoiceBenchmark\manifest.json"
BENCHMARK_SUITE.bat run "D:\VNVoiceBenchmark\manifest.json" "D:\VNVoiceBenchmark\rc870" --target "D:\VNVoice_RC870\VNVoice"
BENCHMARK_SUITE.bat run "D:\VNVoiceBenchmark\manifest.json" "D:\VNVoiceBenchmark\rc871" --target "D:\VNVoice_RC871\VNVoice"
BENCHMARK_SUITE.bat compare "D:\VNVoiceBenchmark\rc870\suite.json" "D:\VNVoiceBenchmark\rc871\suite.json" > "D:\VNVoiceBenchmark\comparison.json"
```

Preflight kiểm tra tồn tại file, đọc duration qua ffprobe, parse cue, biên và thứ tự cue, fingerprint và nguồn trùng. Không chạy model. Là bước riêng, không bắt buộc tự động trong run để giữ tương thích với các suite hiện có. production_corpus chỉ xác nhận số nguồn và lần lặp tối thiểu, không xác nhận đúng chữ, đủ ngôn ngữ hoặc model sẵn sàng. Không đánh đồng overlap cue có chủ ý với lỗi.

Profiling trong comparison.json: mỗi clip có median theo stage và counters với measured/total; median null nếu thiếu một lần đo. ASR calls, optional inference, CTC recall và VAD gap scan có phạm vi khác nhau, có thể chồng nhau, không cộng thành tổng. VAD gap scan không phải toàn bộ VAD. RSS là sampled process-tree RSS, không phải peak tuyệt đối. Chạy --production cho bản tối ưu hiệu năng khi có đầy đủ bằng chứng; gate hiện yêu cầu tốc độ tăng ít nhất 10%, không tự phê duyệt release. RC871 là bản công cụ, không kỳ vọng tăng tốc ASR.

## Kết quả kiểm thử
446 selected tests passed; Python 3.13.5 Linux, FFprobe local; synthetic WAV and mocked ASR, not real model. Không có bộ corpus tham chiếu/model đầy đủ hoặc Windows 11 runtime ở môi trường này. Chưa nghiệm thu Windows, GUI, chất lượng nhận dạng, hiệu năng/RAM trên máy mục tiêu. Không gọi bản này là Production Release. RC872 chỉ nên chọn thay đổi engine sau khi xác định bottleneck từ baseline, hoặc triển khai refactor có bằng chứng tương đương kết quả và không thay đổi policy.
