# RC928 – Adaptive Raw Context Recovery
Kế thừa RC927. Nhánh đối chứng PCM gốc thử cắt phần đệm ngoài cùng có mẫu bằng 0 tuyệt đối khi ngữ cảnh chuẩn vượt ngân sách; giữ tối đa phần đệm ban đầu và ít nhất 300 ms mỗi bên nếu có đủ. Không cắt khoảng giữa các vùng mục tiêu. Kiểm tra lại ngân sách và độ khác biệt của PCM gốc với ngữ cảnh chính trước khi gọi ASR. Cache của ngữ cảnh rút ngắn sử dụng khóa thời gian riêng; không giả mạo kết quả ngữ cảnh chuẩn.

Kiểm thử ASR giả lập: ngữ cảnh chính 1700 ms, đối chứng 1300 ms (ngân sách tổng 3000 ms), phục hồi 500 ms đúng timecode. RC927 sẽ hoãn đối chứng. Phần đệm có mẫu khác 0 không bị cắt. Hồi quy chọn lọc RC870–RC928 và RC99: 388 đạt, 0 lỗi, 18.86 giây.

Giới hạn: chưa có benchmark ASR thật, toàn bộ suite hoặc Windows DPI. Không cam kết tăng tốc toàn video; nhánh mới cho phép thực hiện thêm công việc trong ngân sách thay vì hoãn. Chưa tra cứu cache PCM rút ngắn khi ngân sách khác hoặc bằng 0; chưa tối ưu thứ tự xếp hạng dựa trên ngữ cảnh rút ngắn. Không thêm model.
