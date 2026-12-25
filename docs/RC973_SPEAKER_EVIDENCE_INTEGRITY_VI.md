# RC973 – Kiểm chứng chứng cứ phân vai

Nền RC972. Không thêm model hoặc phụ thuộc.
- Sắp xếp khoảng mẫu, bỏ khoảng ngoài PCM, rỗng hoặc chồng lấn với mẫu đã chấp nhận.
- Khi bật model embedding thứ hai, yêu cầu kết quả cho toàn bộ mẫu mà model chính đã chấp nhận. Thiếu một mẫu thì không dùng nhóm đó để gộp.
- Loại embedding có norm không hữu hạn.
- Không đổi ngưỡng cosine 0.88, không thay đổi timecode hay nhận diện giới tính.

Kiểm thử: 14 bài trực tiếp đạt; hồi quy `PYTHONPATH=src pytest -q tests/*speaker*.py tests/*sherpa*.py`: 256 đạt, 2 bỏ qua, 24.16 giây. Xem reports/rc973_regression.log. Hai nhóm có trùng bài. Chưa đo DER, tốc độ ONNX thực tế, Windows 11/DPI, toàn bộ suite. Chính sách đối chứng đầy đủ có thể giảm số lần gộp đúng khi model phụ trả thiếu mẫu. Không khẳng định cải thiện DER thực tế.
