# RC187 – Professional Video Editor Completion

## Thay đổi
- Bảo toàn cổng metadata RC179; thêm đối chiếu toàn bộ PTS của gói video (sắp xếp theo thứ tự trình chiếu, không theo thứ tự giải mã). Số gói phải bằng số frame khai báo ở cả hai file; chênh lệch từng PTS tối đa 1 ms. Không chấp nhận timestamp thiếu, trùng hoặc không hữu hạn.
- FFprobe đọc packet, không giải mã hình ảnh nguồn. Giới hạn 250.000 packet/file, 60 giây đọc/file, kiểm tra hủy. Không vượt qua cổng mới thì chỉ dùng proxy trong cửa sổ độc lập, không gắn Preview chính. Giữ nguyên kiểm tra giải mã đầu ra, bảo vệ nguồn và xuất độc quyền.
- Khi proxy đang hoạt động không còn hợp lệ, lưu vị trí hiện tại hoặc giữ seek đang chờ trước khi quay về nguồn gốc.
- Cache thumbnail trên ổ đĩa kiểm tra số ảnh yêu cầu, ảnh trùng mốc và cấu trúc dữ liệu; tự bỏ qua cache thiếu, tái tạo khi cần. Không xóa file nguồn.
- Đồng bộ version, tên EXE và script Portable RC187. Không thêm dependency bắt buộc.

## Sử dụng
Biên tập Video > mở nguồn > Proxy > tạo MP4 xem trước. Chỉ gắn vào Preview chính khi cổng metadata và PTS đều đạt. Nếu không đạt, mở proxy độc lập. Nhận dạng, phân vai, xuất video và thumbnail vẫn dùng nguồn gốc.

## Phạm vi chưa nghiệm thu
PTS packet không đồng nghĩa nội dung từng frame hay đồng bộ từng mẫu audio; vẫn giữ cổng bảo thủ cho VFR, SAR và rotation. Không tuyên bố hỗ trợ VFR toàn diện. Có thêm I/O khi tạo proxy, không phát sinh bước này mỗi khi phát lại. Video quá dài hoặc không có đủ metadata có thể chỉ dùng proxy độc lập. Thumbnail trùng timestamp ở viewport quá hẹp có thể không được tái sử dụng từ cache ổ đĩa. Chưa nghiệm thu Qt/Windows 11, native AI hoặc Portable thật. Chưa hoàn thành tối ưu phát Preview, waveform mới, Smart Inspector và responsive.

## Tồn đọng duy trì
Adaptive Batch ASR, Foreground OCR chưa đạt lợi ích tốc độ, lỗi OCR gián đoạn RC182, DER Sherpa, classifier giọng, Natural Dubbing, VieNeu throughput, cache WAV vật lý, Adaptive Chunk Planning, VFR/rotation, phục hồi nền phức tạp, Unified Runtime/Worker Isolation, nghiệm thu Windows/Portable. Không thay đổi mặc định tính năng thử nghiệm.
