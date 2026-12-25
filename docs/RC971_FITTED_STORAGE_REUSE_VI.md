# RC971 – Tái sử dụng lưu trữ checkpoint căn chỉnh

Chỉ khi tái sử dụng kết quả căn chỉnh lần đầu giữa các khoảng trống tương thích, thử liên kết cứng tới một WAV checkpoint có cùng SHA-256. Kiểm tra checksum của liên kết trước khi công bố bằng os.replace. Không liên kết tệp nguồn người dùng hoặc WAV đang xử lý. Nếu không hỗ trợ hard link hoặc ứng viên lỗi, công bố bản sao độc lập như RC970. Mỗi khóa vẫn có tên riêng, có thể xóa hoặc thay thế riêng; việc đọc vẫn sao chép và kiểm tra SHA-256. Không chỉnh sửa nội dung cache tại chỗ. Nếu phần mềm ngoài sửa trực tiếp một inode dùng chung, các khóa liên quan có thể cùng bị lỗi; đọc cache sẽ phát hiện sai checksum và tái tạo.

Giữ nguyên cách tính dung lượng logic khi prune để giới hạn bảo thủ. Không thay đổi khóa checkpoint hay model. Tạo bản sao tạm và kiểm chứng ứng viên vẫn tốn I/O; không khẳng định tăng tốc. Chỉ giảm số bản dữ liệu vật lý nếu filesystem hỗ trợ. Thống kê fit_storage_reuses ghi số lần công bố liên kết thành công.

Kiểm thử: 78 bài chọn lọc, 9.49 giây, gồm 5 bài mới RC971. FFmpeg thật, TTS giả lập trong kiểm thử tích hợp; kiểm tra cùng inode, xóa khóa rồi render lại giống từng byte. Chưa nghiệm thu Windows/NTFS, Qt/DPI, VieNeu-TTS thật, toàn bộ suite, tổng RAM/CPU hoặc benchmark thực tế. Không bổ sung model hay thư viện.
