# RC613 – Intelligent Incremental TTS

Tốc độ là tham số hậu xử lý, không phải tham số synthesize của engine trong pipeline văn bản dài. Checkpoint dùng chung theo văn bản, giọng, mẫu tham chiếu và kế hoạch phân đoạn, không theo tốc độ xuất. Khóa lịch sử 1.0 (float) được giữ. Checkpoint cũ ở tốc độ khác 1.0 hoặc khóa dùng số nguyên 1 không được di chuyển hoặc xóa tự động. Manifest lưu export_speed của lần chạy gần nhất; các file xuất cũ không bị sửa nếu chọn đường dẫn mới. Cùng kế hoạch dùng cùng khóa dự án; tạo lại cưỡng bức cập nhật audio gốc cho các lần xuất sau. Không thay đổi chính sách nhận diện model của checkpoint hiện có, cache dùng chung thử nghiệm, Lồng tiếng hoặc engine FP32.

Chỉnh sửa đoạn qua segment_edits giữ nguyên các đoạn không đổi so với kế hoạch gốc, kể cả đổi tốc độ. Chỉnh sửa trực tiếp toàn văn có thể đổi kế hoạch và vẫn cần tạo lại; chưa có đối sánh gia tăng giữa các văn bản bất kỳ. Kiểm tra tốc độ 0.5–2.0 trước suy luận. FFmpeg cần thiết khi đổi tốc độ.

Kiểm thử: 281 passed in 12.55s (reports/rc613_selected_tests.log). Engine giả lập và FFmpeg thật: ba lần xuất tốc độ 1.0/1.5/0.8 chỉ một lượt tạo audio, thời lượng phù hợp. Kiểm tra tạo lại cưỡng bức, khóa cũ và chỉnh sửa đoạn. Chưa kiểm thử VieNeu/Whisper thật, GUI Windows 11, RAM hoặc hồi quy toàn hệ thống. Không tuyên bố tăng tốc suy luận model lần đầu.
