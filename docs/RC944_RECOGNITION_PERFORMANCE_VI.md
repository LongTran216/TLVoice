# RC944 – Indexed Recognition Conflict Audit

Kế thừa RC943. Tối ưu recovery_content_audit.select_rows: chỉ mục start và prefix max-end bỏ qua các khoảng không thể chồng lấn; giữ nguyên điều kiện xung đột, lựa chọn nội dung, timecode và ngân sách ASR. Báo cáo dùng heapq.nsmallest để lấy đúng 50 ví dụ theo thứ tự cũ.

Kiểm thử: 446 bài hồi quy chọn lọc RC870–RC944 và RC99 đạt. 4 bài mới, gồm 21.360 truy vấn đối chứng ngẫu nhiên với thuật toán vét cạn. Benchmark tổng hợp 3 lần, trung vị, 1000/5000 nhóm giả thuyết rời nhau, cả hai kết quả phụ đề và báo cáo giống nhau; xem reports/rc944_benchmark.json. Không phải benchmark ASR thật. Trường hợp nhiều khoảng lồng nhau vẫn có thể tốn thời gian tuyến tính mỗi truy vấn. Chưa kiểm thử toàn suite, Windows DPI, model thật, CER/WER thực tế hay tự sửa mâu thuẫn. Không có phụ thuộc mới.
