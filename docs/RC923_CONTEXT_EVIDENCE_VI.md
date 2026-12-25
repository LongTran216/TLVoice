# RC923 – Intelligent Context Evidence Reuse

Ghi một con trỏ giới hạn cho mỗi ngữ cảnh chuẩn đã được rút ngắn và phục hồi đủ vùng mục tiêu, trong checkpoint hiện có. Khi ngân sách thay đổi, ưu tiên cache ngữ cảnh chuẩn; nếu không có, xác minh con trỏ, giới hạn ngữ cảnh, dữ liệu PCM bị cắt bằng 0 và stage chính xác (cùng decoder, ngôn ngữ, mode, runtime và phạm vi checkpoint). Chiếu kết quả theo mốc thời gian gốc và chỉ tái sử dụng nếu không còn khe hở từ 1 ms. Kết quả thiếu, lỗi hoặc bị xóa không chặn nhận dạng mới. Không dùng độ phủ làm bằng chứng chính xác về từ ngữ. Con trỏ được đưa vào chính sách dọn cache. Mỗi ngữ cảnh chuẩn chỉ giữ một con trỏ; không truy tìm ngữ cảnh RC922 cũ chưa có con trỏ. Không mở rộng rút ngắn sang raw retry hay tái sử dụng giữa nhóm khác nhau.

Kiểm thử ASR giả lập: phiên đầu nhận dạng 1300 ms cho vùng 1000–1500 ms. Phiên tiếp theo ngân sách 0 hoặc 2000 ms đều tái sử dụng kết quả, không gọi model. RC922 không tra cứu được context 1300 ms khi ngân sách thay đổi. Không suy ra tốc độ ASR thật từ đối chứng này.

372 kiểm thử chọn lọc đạt, gồm RC870–923 và RC99; sửa kiểm thử RC99 để theo đúng chữ ký _video_render(self, preview=False), không đổi logic xuất video. Chưa chạy toàn bộ suite hoặc kiểm thử model thật và Windows DPI. Không thêm model/dependency. ZIP mã nguồn, không chứa runtime/model đầy đủ.
