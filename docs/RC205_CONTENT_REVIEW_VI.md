# RC205 – Selective Content Verification
Nhận dạng lại nhiều câu nguyên ngữ trong một tác vụ, dùng chung PCM/model và checkpoint theo vùng chính xác. Model chỉ nạp khi cache thiếu. Duyệt từng đề xuất, Cancel hủy toàn bộ trước ghi; giữ timecode, không sửa karaoke, vai đã gán, câu khóa hoặc bản dịch liên kết. Kiểm tra chữ ký nguồn và trạng thái bảng trước ghi.

Giới hạn: vùng vẫn theo timecode cũ, không gộp hoặc mở rộng vùng; chưa phục hồi câu thiếu tự động, chưa hợp nhất VAD/CTC, chưa nghiệm thu GUI Windows/model thật. Không đổi chính sách beam hoặc ngưỡng RAM. Cache dùng khóa chứa phiên bản, cấu hình và glossary. Toàn bộ PCM vẫn cần chuẩn bị. Các tồn đọng RC204 và trước đó vẫn giữ.
