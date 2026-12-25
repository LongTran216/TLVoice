# VNVoice Studio RC1068 — Utterance Frame & Native Insertion Evidence
Phiên bản 18.0.250rc1068. Kế thừa RC1067 (Engine 2.9); nhãn Engine 2.10.
Ứng viên mã nguồn, chưa phải bản Portable Offline nghiệm thu trên Windows.

## Phân vai truyện dài
- Phân tích khung phát ngôn gồm chủ thể đứng đầu, hành động nối tiếp, quan hệ đối tượng và động từ phát ngôn kết thúc. Không gán theo tên gần lời thoại nhất.
- Chỉ nhận lời dẫn sau câu trên cùng dòng và động từ phát ngôn rõ ràng. Chặn chủ thể mâu thuẫn, lời giả định, trích dẫn, đại từ chưa rõ, đối tượng có động từ riêng và dấu gọi chính tên người nói.
- Tách thông báo hệ thống có mẫu nhiệm vụ/điểm/thăng cấp hoặc thông báo ngắn được neo bởi mẫu hệ thống trong cùng chuỗi. Không lấy lời nhân vật đang nói về hệ thống làm thông báo.
- Chỉ bổ sung vai cho hàng đang chưa xác định, không sửa vai đã gán hoặc xác nhận; giữ nguyên văn bản và offsets. Mỗi thay đổi có trích dẫn nguồn trong benchmark.
- Đọc hiểu Qwen và lịch ưu tiên RC1067 giữ nguyên; không thêm model.

### A/B nguyên tác Test(2).zip
3 lần chạy độc lập mỗi phiên bản, xen kẽ, Linux/Python 3.12.
- 637.185 ký tự, 5.949 đoạn, bảo toàn toàn bộ văn bản và offsets.
- 939 → 958 câu có tên nhân vật (+19), 12 vai tạm không đổi.
- 16 câu bị xem là lời thoại chưa rõ vai nay được phân loại lại thành thông báo hệ thống.
- 1.645 → 1.610 chưa xác định (giảm 35, gồm 19 tên và 16 thông báo).
- 0 vai cũ bị đổi. Thời gian trung vị 3,548 → 3,698 giây (+4,23%).
- Hai bộ tham khảo do trợ lý gán nhãn, không độc lập: 18/26 → 19/26, 56/89 → 56/89.
- Số đề xuất không tương đương độ chính xác được xác nhận; 1.610 câu vẫn chưa được gán. Chưa chạy Qwen thực.

## Nhận dạng phụ đề: từ bị thiếu trong nội bộ câu
- Từ có timestamp gốc, hai lần kiểm chứng và VAD: mở rộng điều kiện kiểm tra khoảng thiếu nội bộ từ 350ms xuống 200ms khi đủ âm thanh VAD. Không tăng trần số lượt gọi hoặc số giây giải mã hiện có.
- Đòi hỏi chèn từ thuần túy, ánh xạ duy nhất các từ cũ sang câu mới (không đoán vị trí từ lặp), các từ cũ còn nằm đúng gần vị trí gốc, hai lần nhận dạng định vị từ mới nhất quán, từ mới ở trong vùng VAD thiếu và xác suất native từ >=0,55.
- Nếu chỉ khớp văn bản hoặc thiếu timestamp native, vẫn lưu đề xuất nghi thiếu từ để duyệt, nhưng không chuyển vào CTC tự chèn. Bỏ tải/chạy CTC cho báo cáo chỉ chứa đề xuất không đủ bằng chứng; không tiêu ngân sách CTC vào trường hợp này.
- Đối với tiếng Trung có CTC cục bộ, vẫn cần CTC xác minh toàn câu, không đổi thời gian/giọng/kiểu hiển thị; kiểm tra vị trí neo còn nằm trong cue cuối. Tiếng khác chỉ báo cáo đề xuất. Dữ liệu lịch sử không có cờ policy mới vẫn theo cơ chế tương thích cũ.
- Hai lần cùng model chưa phải chứng cứ độc lập hoàn toàn; thông tin timestamp và VAD cũng có thể sai.

### Replay so sánh 8 tình huống
PCM thực trích từ video người dùng, VAD/Whisper/CTC được kịch bản hóa; không phải phép đo WER hay tốc độ mô hình.
- Quyết định đúng 3/8 → 8/8. Chèn đúng 1/2 → 2/2, chặn 4 trường hợp chèn sai từ 4 xuống 0.
- ASR giả lập 12 → 14 lượt, 24 → 28 giây âm thanh xử lý; CTC 5 → 2 lượt. Không suy luận tốc độ ASR thực.
- 100% giữ thời gian cue và thông tin người nói/vị trí. Dữ liệu cấu trúc từ replay thể hiện trong JSON.

## Kiểm thử và sử dụng
- 16 ca unittest mới + 21 ca RC1067; compileall.
- `VERIFY_RC1068.bat` chạy bộ unittest, `--full` chạy thêm bộ hồi quy RC1067.
- `BENCHMARK_RC1068_STORY.bat <source.txt hoặc Test.zip> <RC1067.zip>`.
- `BENCHMARK_RC1068_OMISSION_REPLAY.bat <wav mono PCM16 16kHz> <RC1067.zip>` (audio dài tối thiểu 150 giây).
- Chưa chạy full pytest (môi trường không có pytest), GUI Windows 11, Qwen, Whisper hoặc CTC mô hình thật. ZIP chứa mã nguồn, không kèm model/runtime.
