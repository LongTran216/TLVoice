# VNVoice RC1071 — Narrative Engine 2.13 / Native Boundary Integrity
Bản ứng viên mã nguồn từ RC1070; không thêm model, giữ môi trường CPU offline.

## Phân vai
- Đưa danh tính được xác nhận bởi lời dẫn nguyên văn (source registry, không phải vai suy đoán) tới bộ phân tích mệnh đề đứng sau phát ngôn.
- Nhận biết động từ nói/hỏi/đáp/quát (và cách diễn tả ngữ khí) ở cuối mệnh đề hoàn chỉnh, kể cả khi câu tiếp tục bằng phản ứng hoặc hành động sau dấu phẩy. Nếu thẻ kết thúc bằng dấu hai chấm, chỉ dùng để gán ngược khi có dấu hiệu tiếp lời rõ ràng hoặc một mệnh đề phát ngôn hoàn chỉnh trước dấu phẩy. Một tên xuất hiện gần lời thoại không đủ làm bằng chứng.
- Phân biệt mệnh đề nội tâm có tên rõ và trạng thái/suy nghĩ riêng được giới thiệu trực tiếp bằng dấu hai chấm. Chuyển subtype sang thought khi có đủ bằng chứng; không đổi nội dung gốc. Không dựa vào tiêu đề, tên được gọi hoặc vai AI đã đề xuất. Giữ mọi xác nhận thủ công, không sửa vai hiện có. Bằng chứng lưu đúng offset trong nguyên văn, vẫn phải duyệt.
- Thực chạy offline trên 637.185 ký tự chuẩn hóa, 5.949 đoạn, 2.580 thoại/suy nghĩ: 975→1.000 gợi ý có tên, 1.593→1.568 chưa xác định, 12 vai tạm không đổi; 25 đề xuất mới gồm 14 thẻ đầy đủ, 5 mệnh đề hoàn chỉnh trước dấu phẩy, 2 thẻ tiếp lời và 4 độc thoại nội tâm. Không thay vai đã có. Hai bộ đối chiếu do trợ lý lập (không độc lập) vẫn 19/26 và 57/89. Thời gian parse trung vị 3,79→3,92 giây trên môi trường kiểm thử (2 lượt mỗi phiên bản; không phải Windows).
- Không tuyên bố tăng độ chính xác Qwen. Nhiều câu vẫn chưa được phân vai, giữ nguyên để duyệt.

## Nhận dạng phụ đề
- Với luồng phục hồi native context RC1070 (0,6–2 giây) và tùy chọn high-recall adaptive, đối chiếu các từ native của cue gốc và hai lượt decode context ở ngoài lõi thiếu. Chỉ so sánh từ đủ trong cửa sổ, không cắt mép, tin cậy ≥0,85, điểm câu ≥-0,5, no_speech_prob ≤0,25; hai biên cách ≤60 ms, phủ ≥80% khoảng từ ngắn hơn, ghép duy nhất hai chiều. Tối thiểu 2 từ so được, 1 mâu thuẫn trở lên mới chặn tự chèn; thiếu/không rõ bằng chứng không phải mâu thuẫn.
- Nếu lượt đầu có mâu thuẫn, không tốn lượt decode context thứ hai. Nếu lượt hai mâu thuẫn cũng không tự chèn. Cả hai đưa lại vùng nghi thiếu vào hàng chờ xác minh. Không đổi cue gốc. Đây là dấu hiệu xung đột nguồn, không chứng minh nội dung ứng viên sai.
- Tính lại nhu cầu decode audio cho cặp context đầy đủ (trước đây thiếu padding lượt thứ hai); giữ giới hạn task-wide và local. Không tăng call cap chung.
- Replay kiểm soát trên PCM người dùng: 9 trường hợp mới (nhãn/chữ, ASR, VAD do test dựng) RC1070 6/9 → RC1071 9/9; chấp nhận khi xung đột 3→0, phục hồi đúng 4→4, 26→24 lượt, 46,4→42,0 giây PCM decode (không phải thời gian xử lý). 9 trường hợp hồi quy RC1070: hai bản 9/9, 22 lượt, 35,2 giây PCM. Không khẳng định WER hay tốc độ Whisper thật.

## Kiểm thử, chạy lại
- 90 unittest tập trung từ RC1067–RC1071. VERIFY_RC1071.bat; các model hiện tại không cần tải mới.
- BENCHMARK_RC1071_STORY.bat <source.txt> <RC1070.zip>
- BENCHMARK_RC1071_BOUNDARY_REPLAY.bat <mono_16k_pcm.wav> <RC1070.zip>
- BENCHMARK_RC1071_CONTEXT_REGRESSION.bat <mono_16k_pcm.wav> <RC1070.zip>
- JSON trong reports: rc1071_story_benchmark.json; rc1071_boundary_replay.json; rc1071_context_regression.json.
- Chưa nghiệm thu model Qwen/Whisper/CTC thật, Windows GUI/DPI, RAM/portable offline binary. Bộ pytest lịch sử chưa chạy vì không có pytest. Không thay thế bản đang dùng trước khi nghiệm thu thực tế trên máy đích.
