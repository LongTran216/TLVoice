# RC149 – Hướng dẫn nhận dạng tối ưu

## Cấu hình khuyến nghị
- Phương pháp: Nhận dạng hội thoại (ASR), không Hybrid nếu chỉ cần lời thoại.
- Model: Large-v3 Turbo INT8 hoặc Medium đã cài. Giữ nguyên model khi so sánh hai bản.
- Chất lượng: Thông minh; độ nhạy Cân bằng.
- Tiền xử lý audio: Tự động · kiểm chứng theo vùng; giữ bật Kiểm tra lời thoại bị bỏ sót.
- Kiểm chứng khoảng trống: Whisper · hai cấu hình. Chọn engine độc lập chỉ khi có nhu cầu và model đã cài.
- Đồng bộ lời thoại: Cân bằng để hạn chế thêm inference, hoặc Chính xác nếu cần CTC chọn lọc.
- Bật cache cho sử dụng thông thường; tắt cache khi đo cold benchmark.
- Không bật báo cáo SenseVoice hoặc tự sửa có đối chứng nếu không cần.

## Cách hoạt động
Đường chọn lọc được kích hoạt khi chế độ adaptive/balanced và recall_auto + gap_recovery. VAD ban đầu và cứu vùng giọng nhỏ được giữ; không tạo hai bản lọc toàn nguồn và stereo. ASR chính không bị giới hạn bởi ngân sách phục hồi. Một hàng đợi gồm vùng VAD chưa được phủ và câu bị đánh dấu suspicious. Lọc tần số hoặc gain cục bộ theo đặc điểm tín hiệu. Câu đã có văn bản chỉ thử lại một lần, giữ bản gốc khi không đủ cải thiện. Khoảng trống thử một lần, thêm lần thứ hai chỉ khi có ứng viên hợp lệ; chỉ chèn khi hai kết quả đủ thống nhất và không chồng câu cũ. Kết quả trống hoặc xung đột ghi vào unresolved. Các khoảng ngoài VAD không được coi là im lặng đã xác minh; ghi skipped_no_vad. Chế độ chuyên sâu dùng đường cũ để chống sót trong nguồn khó.

## Ngân sách cho video 180 giây
- Tối đa 12 lượt Whisper bổ sung, tối đa 45 giây tổng âm thanh đầu vào bổ sung, và 90 giây thời gian đo cho lượt gọi + iterator của phần phục hồi (có thể gồm nạp model nếu chưa có). Dừng khởi tạo lượt mới khi chạm một trong ba ngưỡng. Một lượt đang chạy có thể vượt giới hạn; không phải SLA 90 giây cho toàn tác vụ. Cache hit không tính vào giới hạn. Chạy tiếp có thể xử lý thêm các vùng bị hoãn nhờ checkpoint.
- Sherpa/CTC tiếp tục có ngân sách riêng RC146; không phải giới hạn chung tuyệt đối cho mọi engine.
- Thông minh/Cân bằng trong giao diện Hybrid không tự phục hồi đa engine sau ASR; đề xuất vẫn xuất trong JSON. Hybrid 12 FPS chưa được tối ưu thêm ở phiên bản này.

## Đo lại video 3 phút
Dùng cùng video, model, ngôn ngữ, chế độ và phụ đề chuẩn. Chạy cold benchmark, so sánh CER, missed duration, onset/offset P95, RTF. Xem docs/RC145_BENCHMARK_VI.md. Báo cáo coverage.json lưu ở thư mục checkpoint ASR khi bật cache; recognition_performance.stage_seconds gồm prepare, speech_map, primary, recovery, postprocess_alignment. recall_audit gồm decode_calls, call_limit, decoded_seconds, whisper_inference_seconds, deferred, skipped_no_vad và unresolved. Không diễn giải skipped_no_vad là chắc chắn không có lời.

Ví dụ PowerShell tại thư mục VNVoice:

```powershell
.\BENCHMARK_RECOGNITION.bat run "D:\test\video.mp4" "D:\test\reference.srt" "D:\test\RC149" --model large-v3-turbo --language zh --mode adaptive --alignment balanced --recall
```

Chưa có benchmark model thật trên video người dùng. Chất lượng chống sót của đường chọn lọc có thể thấp hơn đường chuyên sâu, nhất là VAD bỏ sót lời nhỏ hoặc nhạc cùng dải giọng. Dùng báo cáo để rà soát hoặc chuyển chế độ chuyên sâu khi cần.
