# VNVoice Studio RC1069 — Source Exchange & Omission Budget
Phiên bản 18.0.251rc1069. Narrative Engine 2.11, kế thừa RC1068.
Ứng viên mã nguồn; chưa phải Portable Offline nghiệm thu trên Windows.

## Phân vai truyện dài
- Lập khung hội thoại liên tục giới hạn 11 lượt, chỉ qua khoảng trắng hoặc một xuống dòng. Ngắt khi có lời dẫn, nhiều dòng, loại lời khác, hoặc vai mâu thuẫn/đã xác nhận.
- Neo người nói phải có dẫn lời nguyên tác ở biên lượt, tên trong registry, và không có bằng chứng chủ thể đối nghịch. Không dùng vai suy ra mới làm neo.
- Suy luận trên quan hệ hỏi–đáp: tên người được hỏi, trả lời ngắn có đối ứng, mệnh lệnh và hành động thực hiện cùng đối tượng, chuỗi câu hỏi nối tiếp khi tác giả nói rõ nhân vật nào bị ngắt lời.
- Ràng buộc lời đáp và lời hỏi tiếp có chủ thể trong lời dẫn, lời nói đối lập với suy nghĩ riêng, tiếng cười được tác giả quy về chủ thể, và ý tiếp nối có cụm từ chung. Không dùng chẵn/lẻ lượt, không coi tên được nhắc như người phát ngôn.
- Ứng viên xung đột bị bỏ. Chỉ thay vai chưa xác định và giữ trạng thái cần duyệt; không thay đổi text, timecode/offset, loại lời hay vai cũ.
- Chưa thay Qwen/prompt của chế độ AI; nâng cấp đường phân vai offline và giữ nguyên các tính năng RC1068.

### Benchmark truyện gốc Test(2).zip
637.185 ký tự, 5.949 đoạn. Ba lần chạy xen kẽ mỗi bản, đối chiếu từng offset và trích dẫn.
- Vai có tên: 958 → 975 (+17); chưa xác định: 1.610 → 1.593; vai tạm 12 → 12.
- Không đổi vai cũ. Gợi ý mới gồm 10 nhóm quy tắc, trong đó chuỗi hỏi–đáp ngắt lời 3 câu, tương phản nói/suy nghĩ 2 câu, tiếp nối lời đáp 2 câu.
- Trung vị thời gian Linux/Python 3.12: 3,656 → 3,677 giây (+0,58%).
- Tập tham khảo do trợ lý ghi nhãn trước: 19/26 → 19/26; 56/89 → 57/89. Không phải bộ gold độc lập; không suy rộng thành độ chính xác chung.
- 1.593 câu chưa rõ vai. Cần đánh giá AI trên truyện dài thực, không tự nâng mức tin cậy của các gợi ý.

## Nhận dạng phụ đề
- Chế độ nhận dạng chọn lọc trong ứng dụng luôn kích hoạt preflight trước lượt kiểm chứng nội dung lần hai. API gọi trực tiếp không truyền cờ giữ quy trình cũ để tương thích.
- Sau lượt đầu, kiểm tra các điều kiện bắt buộc của RC1068: chèn từ thuần túy, ánh xạ duy nhất, timestamp native hợp lệ, các từ cũ không dịch khỏi vị trí, vùng VAD còn thiếu, tọa độ từ mới và xác suất từ >=0,55.
- Nếu lượt đầu không đạt điều kiện mà lượt hai không thể sửa được theo chính sách hai lượt, bỏ lượt thứ hai và giữ báo cáo đơn lượt với nguyên nhân. Không coi đây là im lặng, lời đã đủ hoặc chèn đã xác nhận. CTC vẫn không tự chèn đề xuất đó.
- Nếu đủ điều kiện, bắt buộc kiểm chứng lượt hai và CTC theo chính sách trước. Không tăng ngân sách số lượt/giây âm thanh.
- Telemetry theo dõi số lượt xác minh được bỏ và tổng độ dài vùng tương ứng; đó là số lượt xác minh bị bỏ theo chính sách, không nhất thiết là số lần inference mới thực tế tiết kiệm nếu có cache hoặc giới hạn khác.

### Replay trên PCM video người dùng
Đầu ra Whisper, CTC và VAD kịch bản hóa. Không đo WER hay thời gian chạy model thật.
- 8 tình huống: 8/8 → 8/8 quyết định đúng, 2/2 chèn đúng ở cả hai, 0 chèn sai.
- Lượt ASR giả lập thực gọi: 14 → 10 (-28,57%); thời lượng giải mã 28 → 20 giây (-28,57%); CTC 2 → 2.
- Thử ngân sách 3 lượt/6 giây trên hai cue: trước dùng thứ tự [0,0,1], sau [0,1,1]. Với cùng ngân sách, chèn đúng 0 → 1; không chèn sai; giữ cue đầu ở chế độ duyệt.
- Timecode, người nói, thuộc tính cue đầu ra được bảo toàn.

## Kiểm thử
- 18 ca unittest mới + 16 ca RC1068 + 21 ca RC1067 = 55 ca.
- VERIFY_RC1069.bat; thêm --full để chạy hồi quy RC1068/RC1067 trong môi trường Windows có phụ thuộc.
- BENCHMARK_RC1069_STORY.bat <source.txt hoặc Test.zip> <RC1068.zip>
- BENCHMARK_RC1069_OMISSION_REPLAY.bat <wav PCM16 mono 16kHz dài ít nhất 180s> <RC1068.zip>
- Môi trường hiện tại không có pytest, Qwen, Whisper, CTC thật hoặc GUI Windows. Không tuyên bố nghiệm thu production, WER hoặc chất lượng AI thật.
