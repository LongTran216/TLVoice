# RC582 – Transparent Preview & Recognition Scheduling

Phạm vi: thiết kế thanh điều khiển theo mẫu người dùng, overlay bán trong suốt khi fullscreen, và tối ưu hàng đợi đối chứng thích ứng. Không thêm model/thư viện. Chế độ nhúng giữ điều khiển bên dưới video; fullscreen tái sử dụng cùng widget, đặt lên viewport, không chiếm hàng layout riêng. Tự ẩn sau 2,5 giây; giữ khi rê chuột trên điều khiển, kéo slider, mở popup; khi rời fullscreen dừng timer, gỡ event filter, khôi phục widget, giới hạn kích thước, style và icon. Nền xám trung tính, icon trắng, thanh tua xám sáng. Trạng thái lỗi/Proxy vẫn được hiển thị; trạng thái sẵn sàng không chiếm chỗ bằng nhãn dư thừa.

Nhận dạng: AdaptiveRecallOrder dùng hai FIFO và số thứ tự ban đầu, thay cho quét hàng đợi ở mỗi lượt. Giữ thứ tự từng nhóm, thứ tự gốc khi không có phản hồi, quy tắc chống bỏ đói, chi phí đo được và bổ sung vùng thay thế. Không thay đổi thuật toán AI, ngân sách, timecode hay tiêu chí chấp nhận. Benchmark tổng hợp 5.000 vùng, 3 lượt, đối chiếu thứ tự và thống kê; xem reports/rc582_scheduler_benchmark.json. Không đại diện thời gian toàn bộ ASR.

Kiểm thử: 209 test mở rộng đạt; sau thay đổi nhỏ cuối cùng (giữ thông báo lỗi/Proxy trên fullscreen) chạy lại 38 test đạt. Chưa chạy hồi quy toàn bộ; thiếu PySide6/model, chưa xác nhận GUI/DPI trên Windows 11 hay độ chính xác và tốc độ suy luận thật. Chưa hợp nhất toàn bộ pipeline ASR/phục hồi.

## Checklist Windows
- Mở video ngang/dọc, kiểm tra Preview nhúng theo mẫu và fullscreen: video dùng toàn viewport, overlay không làm co ảnh, nhìn xuyên nền điều khiển.
- Rê chuột, đợi 2,5 giây, kéo tua, mở menu ⋯, kiểm tra CC, tiếng, play/pause, Esc, bấm kép; lặp vào/ra fullscreen, không mất widget hay vị trí phát.
- DPI 100/125/150/175/200%; kiểm tra theme sáng/tối, video lỗi hoặc Proxy; không che mất nút hoặc sai kích thước khi thoát fullscreen.
- Chạy VERIFY.bat, VERIFY_GUI.bat, VERIFY_DPI.bat; kiểm tra benchmark nhận dạng trên video thật và đối chiếu RC581.
