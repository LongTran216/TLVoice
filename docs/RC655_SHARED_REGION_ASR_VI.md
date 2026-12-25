# RC655 – Shared Acoustic Inference Intelligence

- Hợp nhất checkpoint nhận dạng vùng, đối chứng câu và lấy timestamp từ để phân vai khi PCM, bounds, model, ngôn ngữ, beam/patience, hotwords và engine trùng khớp. Thêm phiên bản CTranslate2 vào khóa; không chia sẻ suy luận dùng tiền xử lý, ngữ cảnh hoặc cấu hình khác. Cache mới có namespace riêng nên không nhập checkpoint vùng RC654.
- LRU mềm 128 MiB / 4096 stage trong mỗi shared_region_asr; chạy sau tác vụ hoàn thành, chỉ xóa stage speech hợp lệ về tên, bảo vệ tệp ngoài cache và liên kết. Không giới hạn toàn bộ cache dự án; file đang khóa có thể vượt ngân sách.
- Thêm bộ đếm process-local speech_chunks hit/miss/bypass và số lượt/thời gian suy luận cụm vào acoustic_report khi có báo cáo. Không phải thống kê toàn pipeline.
- 68 kiểm thử chọn lọc đạt (2 mới). Engine giả lập chứng minh dùng chung giữa ba tác vụ, khác glossary/bounds không tái sử dụng sai. Chưa chạy toàn bộ test, GUI Windows/DPI, model/video thật. Chưa dùng chung suy luận phục hồi khác contract, chưa resume giữa lượt, chưa phân loại nhạc/nhiễu hoặc đồng bộ mọi cache đa tiến trình. Không cần model/phụ thuộc mới. ZIP mã nguồn.

