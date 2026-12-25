# RC482 — đối chứng giọng theo ngữ cảnh (thử nghiệm)

RC481 chỉ dùng Qwen đánh dấu câu cần nghe. RC482 thêm công cụ độc lập đối chứng embedding Sherpa với mẫu danh tính được người dùng xác nhận. Không sửa dự án, không suy đoán giới tính. Không cần model mới. Chưa có GUI, chưa nghiệm thu model thật hoặc Windows.

## Quy trình
1. Xuất báo cáo phân vai JSON từ GUI và kết quả kiểm chứng ngữ cảnh JSON. Dùng đúng cùng phiên bản phụ đề.
2. Tách âm thanh từ đúng nguồn video, không cắt đầu hoặc đổi tốc độ: `ffmpeg -i input.mp4 -vn -ac 1 -ar 16000 -c:a pcm_s16le source.wav`.
3. Tạo anchors.json gồm `wav_sha256` và `report_sha256` (lấy bằng PowerShell `Get-FileHash -Algorithm SHA256 <file>`), `anchors` là danh sách các mẫu nghe xác nhận. Mỗi mục chứa `row`, `text`, `start_ms`, `end_ms` đúng nguyên báo cáo và `identity` là tên/mã danh tính (không phải Nam/Nữ). Cần ít nhất 2 mẫu độc lập mỗi người, ít nhất 2 người, và bao phủ những người nói cạnh tranh có thể xuất hiện. Không dùng mẫu bị chồng tiếng. Hash chỉ ràng buộc tệp đã chọn, không chứng minh WAV được tách đúng từ video; người dùng phải xác nhận nguồn.
4. `REVIEW_SPEAKER_ACOUSTIC.bat source.wav speaker_report.json speaker_context_done.json anchors.json result.json --budget 64`
5. Đọc result.json. Chỉ trạng thái proposed_for_manual_approval có đề xuất; mọi trường hợp khác giữ nguyên. Không ghi đè output tồn tại. Nghe lại và gán vai thủ công nếu đúng.

## Giới hạn
Chỉ kiểm tra câu unknown chưa khóa do Qwen đánh dấu. Chưa tìm câu đã gán sai nhưng không được đánh dấu. Cửa sổ 1–3 giây; bỏ qua cue chồng lấn, quá ngắn, PCM thiếu hoặc clip. Đối chứng mọi danh tính tham chiếu hợp lệ, tối đa 4 mẫu/người; ngưỡng cosine .88 và biên .10 là heuristic chưa hiệu chuẩn. Cosine không phải xác suất. Có thể bỏ sót người nói ngoài danh sách. Không tự động sửa. Đọc WAV theo vùng, cache embedding hiện có, ngân sách 0–256 lượt gọi extractor. Không có benchmark model thật, chưa nghiệm thu GUI/DPI/RAM. Kiểm thử sử dụng vector và PCM giả lập. Không xác nhận hoàn thiện toàn bộ chức năng thử nghiệm.
779 passed in 11.24s
