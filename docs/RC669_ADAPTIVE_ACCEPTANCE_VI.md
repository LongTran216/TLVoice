# RC669 – Adaptive Subtitle Acceptance Director

Nền RC668. Sửa lỗi thực tế trong log người dùng: checkpoint ASR trước đây từ chối cả token có start == end. Giữ nguyên token thời lượng 0, không sửa thời gian hoặc xóa chữ. Timestamp đảo ngược, không hữu hạn hoặc vượt giới hạn vẫn bị từ chối; log bổ sung giá trị số để xác định nguyên nhân. Log ban đầu không chứa timestamp cụ thể nên chưa chứng minh đây là nguyên nhân duy nhất của invalid word.

Callback bảng phân vai và timer kiểm tra shiboken6.isValid và trạng thái đóng cửa sổ, dùng đúng đối tượng đã kết nối; dừng timer khi đóng.

Sau giao dịch hỗn hợp, tính lại độ bao phủ từ bản đồ lời nói hợp lệ. Nếu người dùng đã chọn toàn bộ đề xuất của đủ ba nhóm, còn vùng thiếu và độ bao phủ tăng, cho phép thêm tối đa một vòng thu thập tự động trong phiên. Không tự áp dụng hoặc xuất. Nếu dữ liệu không đủ, không cải thiện hoặc chỉ duyệt một phần thì quay về trung tâm. Giới hạn vòng bổ sung chỉ trong RAM; chưa duy trì qua lần khởi động. Chưa phân nhóm xung đột tự động, chưa tách thời gian ASR/chờ duyệt.

34 kiểm thử chọn lọc đạt (reports/rc669_regression.log). Không có nghiệm thu Qt Windows, video nguồn hoặc benchmark ASR thật. Cảnh báo AAC và encoder MFT trong log chưa được sửa; không thể xác nhận lỗi codec từ log đơn thuần. Không yêu cầu model mới.
