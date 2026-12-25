# RC629 – Adjacent Speech Repetition Guard

Bổ sung đối chứng cụm từ lặp liền nhau (1–6 từ) từ transcript ASR trong bước chọn audio phục hồi của Lồng tiếng và Tạo giọng dài. Chỉ đánh dấu suy giảm nếu số lần lặp vượt cả văn bản tham chiếu và bản cũ, tương ứng ít nhất hai từ dư. Chuẩn hóa NFC, không bỏ dấu tiếng Việt; bỏ qua hoa/thường và dấu câu. Giới hạn 4096 từ và 65536 ký tự mỗi văn bản; nếu vượt giới hạn giữ chính sách RC628. Không thêm lượt TTS/ASR. Đây là dấu hiệu từ transcript, không chứng minh lỗi audio. Chưa nghiệm thu model thật, GUI Windows hoặc hồi quy toàn hệ thống. Xem reports/rc629_selected_tests.log.

Phân tích các cửa sổ liên tiếp, loại mẫu không nguyên thủy; các cửa sổ có thể chồng lấn. Không phát hiện mọi dạng lặp không liền nhau; ASR có thể nhận dạng nhầm. Không tự sửa văn bản, cắt audio hoặc đổi tốc độ. Không thay đổi bước chọn đoạn phục hồi ban đầu. FP32 và các tùy chọn thử nghiệm giữ nguyên.
