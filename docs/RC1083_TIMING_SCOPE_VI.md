# RC1083 – Đối chứng biên thời gian và phạm vi VAD
Trạng thái: ứng viên mã nguồn, phát triển trực tiếp từ RC1082 Source Closure. Không chứng nhận production.

## Quy trình
1. Nhận dạng và phục hồi theo chiến lược RC1082, giữ lịch sử vùng đã thử.
2. Trong Hoàn thiện phụ đề, bản đồ quét khoảng trống chỉ dùng xác định vùng thiếu. Nếu thiếu bản đồ toàn nguồn, chọn **Quét lời nói toàn nguồn** (hội thoại, ngoài phiên duyệt tập trung). Quét không sửa phụ đề, không dùng các câu hiện tại làm vùng loại trừ. Kết quả chỉ được coi là đủ phạm vi khi thống kê worker bao phủ toàn bộ PCM đến độ phân giải ms, không có lượt cứu âm nhỏ bị hoãn, không tái sử dụng bản đồ ngoài. Nếu quét toàn nguồn đã chạy nhưng phạm vi chưa đủ, không đề xuất lặp lại cùng lượt; nút vẫn có thể được chọn thủ công.
3. Nghe vùng cần kiểm tra: các biên đầu/cuối đã được PCM phân tích nhưng chưa áp dụng; câu >=100 ms không giao hoặc giao dưới 50% vùng VAD. Đây là ngưỡng triage, không phải sự thật lời thoại. Mỗi loại danh sách bằng chứng giới hạn 256 mục, báo rõ khi bị cắt. Không tự xóa lời, không tự chạy ASR hoặc kéo giãn giọng.
4. Đối chiếu và duyệt timecode, kiểm chứng nội dung, kiểm tra cấu trúc rồi xuất có xác nhận. Bản đồ nhạc hoặc quét khoảng trống không được dùng như bản đồ âm học toàn nguồn để căn chỉnh/đánh giá từ; vẫn dùng timestamp từ khi có. Bằng chứng biên được gắn digest các câu, loại bỏ khi thay đổi văn bản/giờ/vai/thứ tự.
5. Chỉ chuyển hướng khỏi phục hồi khi lịch sử chính xác bao phủ toàn bộ vùng hiện còn thiếu; dấu dừng toàn phiên không đủ.

## Nghiệm thu
- So sánh PCM fixture thật 12 s với mã RC1082, bản đồ lời nói lấy từ SRT tham chiếu (không phải VAD thật): biên 150–500 và 1000–1250 ms hiển thị; câu có ít hoạt động hiển thị thêm 150–1250 ms; cảnh báo câu giả định ở 4–5 s, không thay đổi các cue. Giữ nguyên 991 ms vùng thiếu tham chiếu. Đây không phải CER/WER hay điểm accuracy mô hình.
- Báo cáo: reports/rc1083_final_source/acceptance.json và timing_benchmark.json. Cổng chạy lại:
  `VERIFY_RC1083.bat --baseline "RC1081/VNVoice" --session-baseline "RC1082-original/VNVoice" --mixed-baseline "RC1082-completion/VNVoice" --next-baseline "RC1082-closure/VNVoice"`
- Windows có runtime và model: `VERIFY_RC1083_FULL.bat --models --speech tests/media/rc52/narration.wav --model small`. Kiểm tra thêm toàn bộ màn hình DPI, Portable Offline, ASR/CER/RTF và RAM trên video tiếng Việt/Trung thực, TTS, Sherpa. Báo cáo nguồn không thay thế nghiệm thu.
