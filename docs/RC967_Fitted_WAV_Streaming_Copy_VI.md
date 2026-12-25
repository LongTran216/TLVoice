# RC967 – Hợp nhất sao chép và kiểm chứng WAV

Kế thừa RC966. Khi đọc checkpoint căn tốc độ, sao chép sang bản riêng và tính SHA-256 trên cùng khối dữ liệu (1 MiB); kiểm tra checksum trước khi giải mã kiểm chứng WAV. Khi ghi checkpoint, tính checksum trong lúc sao chép vào tệp tạm rồi công bố nguyên tử như trước. Kiểm tra hủy theo từng khối, kiểm tra dấu vết tệp nguồn trước/sau sao chép và kiểm tra lại nguồn/FFmpeg trước công bố. Không thay đổi khóa checkpoint, định dạng WAV, tốc độ hoặc thuật toán trộn.

Chi phí: hai lượt đọc toàn bộ byte (sao chép và hash) thành một lượt cho riêng cặp thao tác này; kiểm tra WAV vẫn đọc riêng. Không giảm dung lượng checkpoint hoặc số lần suy luận so với RC966. Chưa đo tốc độ thực tế hay RAM toàn ứng dụng. Không yêu cầu model mới.

Kiểm thử: 22 trực tiếp, 82 hồi quy chọn lọc (có trùng). Bao gồm kiểm thử FFmpeg thật từ các nhóm RC965/966/131, đối chiếu byte, checksum và hủy trước sao chép. Chưa nghiệm thu Windows 11, Qt, DPI, model thật hoặc toàn bộ suite.
