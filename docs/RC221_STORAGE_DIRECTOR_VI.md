# RC221 – Unified Cache & Storage Director

Cài đặt > Cache nhận dạng · Lưu trữ. Bấm Thống kê để đọc metadata; chọn giới hạn mềm 0–1024 MiB (mặc định 128) và bấm Dọn theo giới hạn, xác nhận. Không tự dọn khi khởi động. Tác vụ sử dụng hàng đợi và hỗ trợ hủy giữa các mục.

Phạm vi: decoded_pcm/*.zip, consensus_evidence/<hash>/evidence.json, speaker_cache/refinement/<hash>/evidence.json. Chỉ tên hash chính xác. Dọn cũ trước theo mtime, dùng khóa stripe hiện có với timeout 0, xác minh metadata ngay trước xóa. Bỏ qua liên kết và không dọn nếu quét ban đầu có lỗi. Thống kê lại sau dọn. Không xóa khóa, thư mục, model, dự án, checkpoint TTS/ASR/audiobook hay file khác. Các cache này có thể tái tạo; xóa có thể làm lượt nhận dạng sau chậm hơn.

Giới hạn: quota chỉ áp dụng theo yêu cầu, không phải quota tự động toàn ứng dụng. Reader không giữ khóa trong mọi đường đọc; có thể cache miss và tái tính. Metadata không phải khóa file tuyệt đối trước thay đổi bên ngoài. Dung lượng logic, không phải số block thực giải phóng. Chưa nghiệm thu GUI/NTFS/Windows hoặc model thật, chưa chạy toàn suite. RC220 giữ nguyên.
