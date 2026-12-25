# RC564 – Unified Processing Optimization

## Thay đổi
- `speech_first.transcribe` nhận `prepared_chunk` nội bộ cho đúng một vùng PCM mono 16 kHz float32 đã đọc trong tác vụ. Kiểm tra kích thước, kiểu, phạm vi WAV; sao chép trước khi đưa model để bảo vệ dữ liệu dùng kiểm chứng. Không đổi ngưỡng, Beam, acoustic preprocessing, timestamp, checkpoint stage hoặc suy luận. Chỉ các caller có PCM riêng đã xác minh sử dụng đường này.
- `point_asr` và nhánh vùng riêng (không packed) trong `dialogue_recovery`: bỏ lượt đọc và chuyển đổi int16 sang float32 thứ hai cho vùng đã đọc. Cache kết quả ASR vẫn được kiểm tra trước. Không đổi packed/deep recovery và OCR.
- `speaker_acoustic_workspace` và `unified_av_workspace`: truyền checkpoint PCM tùy chọn theo cùng nút resume ASR từ GUI. Dùng `prepare_audio` hiện có (kiểm tra nguồn, hash, executable, checksum, giới hạn cache). Nếu tắt resume, vẫn giải mã trực tiếp. AAC phục hồi vẫn bị từ chối trong đối chứng giọng. Không đổi logic embedding hay danh tính. Không thêm model, thư viện, nút hoặc mặc định mới.

## Đối chứng
87 kiểm thử chọn lọc đạt sau khi thay phiên bản, gồm 5 test cases mới: đối chứng mẫu đầu vào model và kwargs/timestamp (model giả lập), chặn đọc lại PCM, giữ nguyên mẫu kể cả khi model ghi dữ liệu, kiểm tra shape/dtype, truyền checkpoint/hủy và từ chối AAC phục hồi, FFmpeg thật giải mã một lượt cho hai yêu cầu cache và PCM giống nhau từng byte. Không đo WER, CER, RTF hoặc RAM trên Windows. Cache có chi phí đọc hash/ghi dữ liệu và có thể không có lợi với mọi tệp; không bật thêm mặc định. Cache PCM giới hạn hiện hành giữ nguyên. Checkpoint ASR phụ thuộc version có thể cần tạo lại nếu không thuộc family ổn định.

## Phạm vi chưa nghiệm thu
Không thay đổi OCR, packed recovery, tổng hợp TTS và xuất video trong RC564; chưa nghiệm thu toàn diện. Không kiểm chứng GUI/DPI/model thật trên Windows. Chạy VERIFY.bat, VERIFY_GUI.bat, VERIFY_DPI.bat; thử video dài, nhận dạng tại điểm, vùng riêng, đối chứng giọng và tổng hợp với resume bật/tắt; so sánh thời gian và RAM cùng dữ liệu. Không xóa cache/model cũ để bảo đảm rollback.

## Benchmark có thể tái lập
Trong thư mục VNVoice, PowerShell:
```
$env:PYTHONPATH='src'
python scripts/benchmark_rc564_processing.py 'D:\video\sample.mp4'
```
Script dùng thư mục tạm, so sánh hai lượt giải mã riêng với hai yêu cầu dùng cache chung, kiểm tra SHA-256 đầu ra. Không ghi vào video nguồn hoặc cache dự án. Hai phép thử tổng hợp trên Linux (WAV 20s và MP4 180s, hình đen + sine AAC) được lưu trong reports/RC564_BENCHMARK.json; chỉ một cặp mỗi mode, không kiểm soát warm-up, không phải số liệu tốc độ ASR. Đầu vào thực tế có thể khác nhiều; video lớn có thể tốn thời gian hash, và PCM vượt ngưỡng cache sẽ không lưu.
