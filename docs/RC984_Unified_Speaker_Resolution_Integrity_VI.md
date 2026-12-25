# RC984 – Thống nhất kiểm chứng đề xuất sửa phân vai

RC983 có thể ẩn đề xuất vì timecode không hợp lệ ở review_queue nhưng resolve vẫn chấp nhận nếu gọi trực tiếp. RC984 kiểm tra timecode nguyên, không âm, thời lượng dương của cả hai câu trước khi dùng cặp chứng cứ; proposals chỉ trả đề xuất có ít nhất một mẫu độc lập hợp lệ. Dòng phụ đề trùng bị từ chối, anchor trùng bị loại khỏi chứng cứ, danh sách ID tham chiếu chuyển thành set để giảm chi phí tra cứu. Chính sách bảo thủ, không tự đổi vai, không đổi model/ngưỡng.

9 trường hợp kiểm thử mới; 40 kiểm thử trực tiếp và 75 hồi quy chọn lọc đạt (trùng nhau). Hồi quy mở rộng hết thời gian ở khoảng 51%, chưa nghiệm thu Qt/Windows/DER/model thật. Không có benchmark tốc độ tổng thể hoặc dữ liệu hội thoại thật. Không cần tải model mới. ZIP mã nguồn, không chứa toàn bộ runtime/model.
