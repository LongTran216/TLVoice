# VNVoice Studio RC1070 – Narrative Engine 2.12 / Native Context Retry
Ứng viên **mã nguồn**, dựa trên RC1069. Không chứa runtime hoặc model; giữ các model hiện có và thiết lập CPU offline. Không thay giao diện chính.

## Phân vai truyện dài
- Lập hai kế hoạch (trộn các vai và tách nhóm chưa xác định/vai tạm). Tự chọn phương án tách chỉ khi cùng ngân sách hai lượt độc lập xử lý được nhiều câu chưa rõ vai hơn. Giữ mọi mục tiêu, gồm cả các vai đã gợi ý cần rà soát, và thứ tự trong nhóm ưu tiên. Không ghi đè vai khóa thủ công.
- Phân biệt lời dẫn trực tiếp quanh lượt thoại với trích dẫn danh tính ở xa. Mỗi lượt AI phải trích dẫn ít nhất một lời dẫn thuộc phạm vi sở hữu cục bộ; bằng chứng ngữ pháp và danh xưng trực tiếp từ nguyên văn được bổ sung vào phạm vi. Nếu phạm vi rỗng hoặc trích sai, không nhận đề xuất. Hai lượt nhận cùng scope, không biết kết quả nhau. Chỉ đề xuất, không xác nhận tự động. Đây là ràng buộc nguồn, không phải chứng minh ngữ nghĩa. Prompt mới tạo khóa cache mới; lần đầu sau nâng cấp có thể phải chạy suy luận lại.
- Trên nguyên văn Bất Bại Thăng Cấp (637.185 ký tự, 5.949 đoạn, 2.580 thoại/suy nghĩ), kế hoạch 8K với 40/100/200 call đưa 208/468/847 → 240/583/1.049 câu chưa rõ vai (gồm vai tạm) vào phạm vi hai lượt. Khi đủ ngân sách, giữ kế hoạch trộn. 4K với 100 call không đổi (200); với 200 call 397→400. Đây là số mục tiêu có thể gửi, giả định không cache, không overflow và đủ tài nguyên; không phải số câu phân đúng. Offline không đổi: 975 có tên, 1.593 chưa xác định, 12 vai tạm. Mẫu 8K/100: 577/583 có lời dẫn cục bộ trong context trước khi tăng cường bằng chứng nguồn. Không đo Qwen thực, không kết luận accuracy.
- Không tự dùng kết quả trong nhánh cũ làm nhãn chuẩn. Các vai chưa chắc phải duyệt.

## Nhận dạng phụ đề
- Trong chế độ phục hồi thích nghi high recall, nếu lượt cô lập rỗng/yếu và lượt context trả đoạn vượt mép vùng VAD 0,6–2,0s, chỉ xem các từ native đầy đủ bên trong vùng. Chỉ gọi lượt context khác khi ứng viên đủ tin cậy; bắt buộc trùng nội dung chuẩn hóa, timestamp native sai lệch ≤80ms ở biên chung, không đè cue có sẵn. Không chặt từ cắt mép; không ép timecode. Không sửa các nhánh decode đã thành công. Giữ vùng còn thiếu trong báo cáo và hàng đợi xác minh. Tôn trọng budget.
- Replay kiểm soát trên PCM thực 9 trường hợp (VAD, output Whisper do test cung cấp): đúng quyết định 8→9; phục hồi đúng 2→3, sai 0→0; 19→22 lượt, 28,6→35,2 giây PCM đưa vào model. Trade-off: +3 lượt (+6,6 giây PCM), không phải thời gian chạy thật. Không khẳng định WER, tốc độ hoặc chất lượng model thật.

## Kiểm thử
- 66 unittest có mục tiêu (RC1067–RC1070), không cần tải model. Chạy `VERIFY_RC1070.bat` sau INSTALL.
- `BENCHMARK_RC1070_STORY.bat <source.txt> <RC1069.zip>`
- `BENCHMARK_RC1070_CONTEXT_REPLAY.bat <mono_16k_pcm.wav> <RC1069.zip>`
- JSON trong reports: rc1070_story_planning.json, rc1070_context_replay.json.
- Chưa nghiệm thu Qwen, Whisper, CTC thật, Windows 11 GUI/DPI, RAM thực, portable offline binary; môi trường hiện không có pytest nên chưa chạy bộ pytest lịch sử. Không coi candidate là release hoàn thiện. Kiểm tra thực tế trên máy đích trước khi thay bản đang dùng.
