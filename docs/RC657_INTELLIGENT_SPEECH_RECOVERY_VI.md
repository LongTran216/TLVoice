# RC657 – Intelligent Speech Recovery Director

Nâng cấp từ RC656. Với các mode phục hồi rõ ràng, cache thô được khóa theo cửa sổ ngữ cảnh thật, ngôn ngữ, mode, tham số nhận dạng, phiên bản CTranslate2 và namespace riêng. Thư mục checkpoint cha của worker đã ràng buộc PCM, model và Faster-Whisper. Không tái sử dụng checkpoint chiếu vùng RC656 trong nhánh mới. Nhánh legacy không chỉ định mode giữ cơ chế cũ để tương thích.

Kết quả rỗng là một lần thử đã hoàn thành, không phải bằng chứng không có lời thoại. Cùng cửa sổ/cấu hình có thể chiếu lại kết quả thô vào vùng đích mới mà không suy luận; thay đổi cửa sổ hoặc mode phải nhận dạng lại nếu không có cache tương ứng. Kết quả chỉ lưu sau khi iterator hoàn tất; dữ liệu malformed không được chuẩn hóa vào cache. Các nhóm có cache hợp lệ được chiếu trước xếp hạng âm học, không tiêu ngân sách ASR mới. Thống kê thêm context_cache_hits, empty_context_hits và routes (phương pháp tiền xử lý thực sự được gọi). Dọn cache nhận biết namespace mới bằng cơ chế LRU cha hiện hữu.

Giao diện RC656 và các thao tác chọn toàn bộ, nghe vùng, chọn ưu tiên được duy trì, cập nhật tiêu đề RC657. Không thêm model hay thư viện. Không tự bổ sung hoặc xóa vùng thiếu.

Kiểm thử chọn lọc: 159 đạt, gồm 5 mới; 2,95 giây trong môi trường thử nghiệm. Chưa chạy toàn bộ suite, GUI Windows/DPI, model/video thật, WER/CER. Chưa hoàn thiện lựa chọn mode tự động theo vùng, sổ phương pháp thất bại xuyên mọi engine, tiếp tục tự động sau duyệt, đồng bộ đa tiến trình, cache toàn pipeline hoặc khôi phục giữa iterator. Cache chia nhóm theo ngân sách vẫn có thể bỏ lỡ kết quả của nhóm con nếu kế hoạch nhóm khác đi; việc quét PCM ban đầu vẫn còn. Không có bảo đảm tăng tốc/độ chính xác trên media thực tế.
