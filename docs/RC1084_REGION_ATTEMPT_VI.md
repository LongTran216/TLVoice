# RC1084 – Phục hồi theo bằng chứng từng vùng
Ứng viên mã nguồn VNVoice 18.0.266rc1084, kế thừa RC1083 Timing Evidence. Chưa chứng nhận Windows/Portable Offline.

## Mục tiêu
Giảm việc chạy lại vùng đã thử khi ngân sách ngắt ở giữa lượt. Các nhóm nhận dạng tự động, hoàn thiện tự động và duyệt tập trung đều dùng lịch sử cùng snapshot. Bằng chứng không phải kết luận lời thoại chính xác, không coi kết quả ASR rỗng là khoảng lặng.

- Nhận dạng theo cụm ghi các vùng PCM bằng 0 chính xác và các vùng đã thực hiện ASR chính hợp lệ. Phục hồi ngữ cảnh ghi riêng vùng đã thực hiện và bị hoãn. Chỉ xác nhận nguyên vùng đích khi đủ bằng chứng cả hai giai đoạn và không còn lượt ngữ cảnh hoãn, hoặc PCM gốc bằng 0. Không xác nhận vùng bị cắt, dữ liệu sai, đề xuất ngoại lai hoặc vùng bị người dùng từ chối. Bằng chứng cả nhóm cũ vẫn dùng được; kết quả partial cũ không được suy đoán thành hoàn tất.
- Lưu đúng phần đã thử vào checkpoint cùng nguồn/cue/model/cấu hình. Sau duyệt tập trung có thể tiếp tục từ lịch sử này. Không tự xác nhận lượt chuyên sâu là một lượt cân bằng. Không dùng dấu dừng toàn nhóm để bỏ vùng chưa thử.
- Khi bản đồ chưa tồn tại, luồng tự động có cue dùng quét độc lập toàn nguồn một lần, callback tiếp tục đúng công đoạn; nếu không có cue hay vùng đã biết, lượt quét thường đủ phạm vi sẽ được ghi nhận, không bắt quét lần hai. Bản đồ một phần không dùng làm chứng cứ âm học timecode.
- Bổ sung nhãn chính xác vùng mâu thuẫn PCM/VAD, hoãn theo ngân sách, cần kiểm tra timecode hoặc thử phương pháp khác trong danh sách nghe. Không cấp thêm lượt ASR chỉ dựa trên nhãn.
- Hiển thị giây vùng thiếu hiện tại đã thử và chưa có bằng chứng xử lý; vẫn giữ các vùng chưa xác minh trong báo cáo.

## Benchmark thực nghiệm có kiểm soát
Trên WAV thoại 12 giây của dự án, ba vùng đích 500–960, 4000–5000, 8500–9548 ms, mô phỏng decoder không trả câu, giữ ngân sách bằng nhau. Vùng 4–5 s PCM bằng 0, vùng cuối đã xử lý theo cụm và ngữ cảnh, vùng đầu bị hoãn. RC1083 không ghi được vùng đã thử vì lượt chưa hoàn tất; RC1084 ghi đúng 2048 ms, để lại 460 ms. Lượt sau: đích 2508 → 460 ms (giảm 81,7%); tổng PCM gửi decoder 69696 → 32320 mẫu (4,356 → 2,020 s, giảm 53,6%); số vùng hoãn 1 → 0. Lượt đầu giống hệt, không tạo câu giả. Đây là benchmark lịch xử lý dùng PCM thực và decoder giả lập, không phải WER/CER, tốc độ thực tế hay RAM Windows.
- Cổng nguồn: `VERIFY_RC1084.bat --baseline "RC1081/VNVoice" --session-baseline "RC1082-original/VNVoice" --mixed-baseline "RC1082-completion/VNVoice" --next-baseline "RC1082-closure/VNVoice" --region-baseline "RC1083/VNVoice"`.
- Cổng đích: `VERIFY_RC1084_FULL.bat --models --speech tests/media/rc52/narration.wav --model small`. Cần Windows 11 CPU-only 16 GB, môi trường và mô hình cài thực; đo WER/CER, RTF, RAM trên video tiếng Việt/Trung có tham chiếu, kiểm tra PySide6/DPI, TTS/Sherpa, Portable Offline.
