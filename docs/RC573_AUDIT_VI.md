# RC573 — Intelligent Recognition & Recovery

- Cache nội bộ bounded (8 entries, 1 MiB) dùng lại kết quả thực sự rỗng khi PCM, mapping tương đối, ngôn ngữ cụ thể và tham số giải mã trùng khớp. Không cache các kết quả có dòng nhưng bị từ chối. Không suy diễn rỗng là im lặng; vẫn giữ residual cho đối chứng sâu.
- Phục hồi sâu kiểm tra checkpoint đã xác thực trước khi quét PCM. Caller hiện hành ràng buộc checkpoint với fingerprint nguồn và model, cấu hình. Không thay đổi thuật toán suy luận hay ngân sách.
- Thử model giả lập: hai vùng 13 giây có PCM giống nhau: 2 -> 1 lượt, 26 -> 13 giây input mới; 26 giây vẫn chưa được xác nhận. Một mẫu PCM khác biệt không dùng lại kết quả.
- 148 kiểm thử chọn lọc đạt (bao gồm 3 test mới); 38 test nhóm con đạt, không cộng dồn. Điều chỉnh một trường hợp test RC512 về kết quả rỗng, thay bằng kiểm thử RC573 với đối chứng baseline và bảo toàn residual. Không chạy hồi quy toàn bộ; chưa nghiệm thu Windows GUI/DPI, RAM hoặc model thật. Không thêm model/thư viện. Đây là bản ứng viên, không tuyên bố tăng tốc toàn tác vụ.
