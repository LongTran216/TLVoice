# RC922 – Adaptive Context Budget Intelligence

Trong balanced/deep residual recovery, một singleton không đủ ngân sách cho context chuẩn có thể được xét lại. Chỉ bỏ các mẫu PCM bằng 0 tuyệt đối ở hai đầu ngoài vùng mục tiêu, giữ tối đa 300 ms đệm gốc mỗi phía nếu có sẵn; thực tế giữ ít nhất 300 ms khi đệm ban đầu đủ dài. Chỉ rút ngắn vừa đủ ngân sách. Không thay đổi context vốn đủ ngân sách, không cắt tín hiệu khác 0, không mở rộng ngân sách. Context mới có khóa checkpoint và mốc thời gian riêng. Vùng không phục hồi vẫn tồn tại.

Kiểm thử tổng hợp: vùng 1000–1500 ms, context chuẩn 400–2100 ms (1700 ms), ngân sách 1300 ms. RC921 hoãn; RC922 dùng context 600–1900 ms (1300 ms), ASR giả lập trả về cue 1000–1500 ms. 400 ms đệm được bỏ, tương đương 23,53% context chuẩn; đây là khả năng tiếp nhận vùng trước đó bị hoãn, không phải giảm tổng thời gian ASR so với RC921 (vốn không gọi ASR trong tình huống này).

417 passed, 1 skipped trong suite chọn lọc. Chưa kiểm thử ASR thật hoặc DPI Windows. Chưa có cơ chế tra cứu mọi context rút ngắn khi ngân sách thay đổi, hoặc rút ngắn raw retry. Không thêm model hay dependency. Không bao gồm runtime/model đầy đủ.
