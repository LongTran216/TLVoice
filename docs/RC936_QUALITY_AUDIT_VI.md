# RC936 – Kiểm chứng chất lượng phục hồi

- Nhánh phục hồi bổ sung sử dụng bộ chọn giả thuyết bảo thủ thay cho hàm hợp nhất có thể nối văn bản hoặc cắt biên timecode khi chồng lấn.
- Giữ giả thuyết hợp lệ đầu tiên theo thứ tự thời gian, loại giả thuyết chồng lấn; không khẳng định giả thuyết đầu tiên chính xác hơn. Xung đột nội dung được ghi nhận để nghe đối chiếu, kể cả khi vùng phủ hoàn chỉnh. Báo cáo có tối đa 50 ví dụ, số đếm gồm cả các lần kiểm tra ứng viên checkpoint; không phải số câu sai thực tế.
- Không tự động cấp ngân sách hay thay model. Không thay đổi những pipeline ngoài recover_residual.
- Kiểm thử mới: 3 (xung đột, trùng nội dung, tích hợp ASR giả lập đầy vùng phủ nhưng cần duyệt). Hồi quy chọn lọc RC870–RC936 và RC99: 407 đạt.
- Chưa có benchmark ASR thật, nghiệm thu Windows/DPI, toàn bộ suite; chưa giải quyết xung đột giữa mọi nguồn nhận dạng hoặc có giao diện duyệt từng xung đột. Có thể giữ lại ít nội dung hơn khi các câu thực sự chồng lấn; cần nghe đối chiếu.
