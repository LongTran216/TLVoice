# RC926 – Adaptive Residual Context Intelligence

Nâng cấp trực tiếp RC925. Lưu riêng liên kết checkpoint ngữ cảnh rút ngắn có kết quả từng phần, tối đa 8 ứng viên mỗi ngữ cảnh. Khi gộp vùng, kiểm tra lại điều kiện ngữ cảnh, PCM đệm bằng 0, checkpoint và cấu hình nhận dạng trước khi tổng hợp chứng cứ. Ưu tiên chứng cứ chuẩn, sau đó PCM gốc, rồi chứng cứ rút ngắn; giữ nguyên cơ chế loại trừ chồng lấn RC925. Không nâng kết quả từng phần thành checkpoint hoàn chỉnh. Bổ sung liên kết mới vào quy tắc quản lý checkpoint.

Hai kiểm thử mới: tái sử dụng 300 ms từ ngữ cảnh rút ngắn trong nhóm mục tiêu 1000 ms, không suy luận thêm; liên kết không hợp lệ bị bỏ qua. 17 kiểm thử RC922–926 đạt; hồi quy chọn lọc RC870–926 và RC99: 382 đạt trong 20.31 giây (reports/rc926_regression.log).

Giới hạn: chưa tối ưu ngữ cảnh PCM gốc mới; chưa mở rộng tái sử dụng từng phần sang mọi trường hợp vùng đơn hoặc checkpoint cũ chưa có liên kết. Kiểm thử ASR giả lập, chưa benchmark model thật, toàn bộ suite hoặc DPI Windows. Không thêm model hoặc tăng ngân sách. ZIP mã nguồn, không chứa runtime/model.
