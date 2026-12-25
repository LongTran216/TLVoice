# RC661 – Intelligent Subtitle Synchronization

- Đối chiếu vùng nghi thiếu với phần mở rộng của đề xuất timecode khớp chữ, chỉ tính khoảng timestamp từ thực tế; loại đề xuất gần đúng hoặc mở rộng theo VAD.
- Lưu thống kê vùng phủ đủ/một phần cùng snapshot timecode hiện có; dữ liệu không hợp lệ bị từ chối.
- Đề xuất duyệt timecode trước nếu có ít nhất một vùng phủ đủ và bằng chứng bao phủ ít nhất 50% thời lượng nghi thiếu. Không loại bỏ vùng nghi thiếu, không tự sửa nội dung/timecode.
- Kiểm thử chọn lọc: 64 đạt. Chưa nghiệm thu GUI Windows, ASR thực tế, toàn bộ hồi quy. Không thêm model.

Ngưỡng 50% là heuristic điều phối, chưa hiệu chỉnh bằng dữ liệu thật. Cache lưu thống kê, chưa lưu đề xuất để duyệt lại không cần suy luận. Không phân loại chắc chắn nhạc/tiếng ồn, không chứng nhận nội dung chính xác.
