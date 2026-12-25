# RC911 – Waveform tăng dần

Từ RC910, menu Tạo chi tiết vùng Timeline chỉ giải mã phần chưa được phủ bởi hợp các vùng waveform của cùng nguồn trong snapshot hiện tại. Thumbnail vẫn dùng quy tắc trùng khoảng chính xác. Không dùng dữ liệu nguồn khác. Giới hạn 8 lượt audio mỗi yêu cầu, 120 giây mỗi nguồn, 600 giây tổng, 512 điểm mỗi vùng và kho 64 vùng giữ nguyên. Khi vùng phân mảnh, ưu tiên khoảng trống lớn trong từng nguồn; khoảng bị hoãn vẫn có thể yêu cầu lại. Không tự tăng độ phân giải vùng cũ khi zoom. Không đổi engine AI hoặc tự ẩn Preview.

Kiểm thử Linux: 97 ca chọn lọc đạt (3,00 giây), gồm 4 ca mới. WAV tổng hợp 10 giây: yêu cầu 0–6s rồi 4–10s, chỉ giải mã thêm 6–10s (512 điểm thực tế). Chưa đo tốc độ/RAM tổng thể, chưa nghiệm thu Windows Qt.
