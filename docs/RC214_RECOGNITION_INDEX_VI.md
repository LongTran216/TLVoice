# RC214 – Intelligent Recognition & Speaker Optimization

- Chỉ mục khoảng người nói dùng chung giữa kiểm tra câu và từ; giữ nguyên thuật toán tính điểm, ngưỡng, thứ tự và điều kiện bảo vệ.
- Chỉ đánh giá bằng chứng người nói của các từ đã khớp nội dung trong ứng viên; lưu kết quả trong phạm vi một lượt đề xuất.
- Giới hạn danh sách khoảng người nói dùng để kiểm tra chồng lấn bằng chỉ mục giao thời gian.
- Kiểm thử mô phỏng 500 từ, 2 từ được đánh giá thay vì 500. Không phải benchmark suy luận Whisper/Sherpa.
- Không thay đổi thiết kế chữ RC213, ngưỡng RAM hoặc thêm thư viện.

Kiểm thử chọn lọc: 199 đạt, 1 bỏ qua (7,11 giây). Chưa chạy toàn bộ suite, Windows/Qt/model thật. Chưa hoàn thiện tái cấu trúc nhiều câu liền kề, ánh xạ nhân vật, CTC chọn lọc, tự phục hồi RAM và quota cache. Chưa có benchmark toàn tác vụ.
