# RC182 – Recognition Workflow Simplification
- Bỏ nút Kiểm tra nguồn · đề xuất phương pháp: chỉ dùng metadata, không kiểm chứng phụ đề cứng; giữ module recognition_source cho tương thích Python, không gọi từ GUI.
- Giữ ASR, Hybrid Trung, phụ đề mềm và kiểm tra kỹ thuật bắt buộc. Không tự chạy thêm OCR/ASR để đề xuất.
- Tìm vùng tự động: một probe cho cả lượt, tái dùng PNG đã trích tại mốc đề xuất, kiểm tra chữ ký nguồn. 16 mẫu mặc định: trước đây 18 probe và 17 lần trích ảnh nếu tìm được vùng; nay 1 probe và 16 lần trích. Nếu không tìm được vùng có thể cần thêm ảnh mặc định. Bộ nhớ giữ tối đa 24 PNG nén trong lượt tìm vùng.
- Gộp callback gợi ý cấu hình khi đổi chế độ; tái dùng kết quả inspect_asr trong một lượt cập nhật danh sách; giữ kiểm tra model tại thời điểm bắt đầu tác vụ.
- Trích phụ đề mềm vẫn kiểm tra lại stream trước khi trích vì đây là kiểm tra an toàn, không phải đối chứng AI dư thừa. Hybrid vẫn yêu cầu người dùng xác nhận vùng chữ; không tự suy đoán.
- Rà soát toàn bộ module Python: không thấy file Python trùng byte hoặc định nghĩa hàm trùng tên trong cùng module/lớp trực tiếp; chưa chứng minh không có thuật toán tương tự hoặc đường suy luận trùng trên mọi tác vụ.
- Giữ các tính năng thử nghiệm chưa nghiệm thu như trước. Không thêm dependency.
