# RC581 – Adaptive Recognition Pipeline

Nguồn RC580. Thay đổi recall_verifier.py: chỉ mục theo start, prefix max end, truy vấn bisect; giữ điều kiện chồng lấn nghiêm ngặt cũ. Tích hợp ở chọn vùng, xét vùng thay thế và xác nhận trước khi chèn. Các câu mới được đưa vào bộ đệm ngay, tái dựng chỉ mục theo lô, không sắp xếp toàn bộ sau mỗi câu. Dữ liệu thời gian không hữu hạn dùng điều kiện cũ. Không đổi thuật toán ASR, ngân sách, model, UI hay timecode.

Kiểm thử: 306 đạt (8.16 giây); 5 test mới kiểm tra tương đương, ranh giới, vùng lồng nhau, dữ liệu không hữu hạn và cập nhật sau chấp nhận/tái dựng. Benchmark tổng hợp 10.000 câu, 2.000 truy vấn không chồng lấn, 3 lượt: trung vị quét cũ 1.221205 s, chỉ mục (gồm khởi tạo) 0.004874 s, ~250.5 lần, kết quả giống nhau. Đây là trường hợp nhiều truy vấn không chồng lấn, không phải tốc độ suy luận AI hoặc toàn tác vụ. Với ít truy vấn, chi phí dựng chỉ mục có thể làm lợi ích thấp hơn.

Chưa hồi quy toàn hệ thống, chưa nghiệm thu Windows GUI/DPI/RAM/model thật; chưa hoàn thành hợp nhất toàn bộ pipeline nhận dạng chính và phục hồi. Không cần model/thư viện mới.
