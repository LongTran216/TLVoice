# RC91 — Nghiệm thu và phạm vi

## Đối chiếu bản nguồn
RC90 do người dùng tải lên và RC89 có cùng SHA-256: `f83b3c3a010d0caed28ab158a7ac9555eeb22ecf6bdfe4f4981825915a1f1714`. `pyproject.toml` bên trong vẫn ghi 18.0.6rc89. Không có bằng chứng rằng bản RC90 đã được sửa hoặc kiểm thử. RC91 cập nhật phiên bản, mã nguồn và script portable thực sự.

## Đã triển khai
- Thu gọn toàn bộ ProTimeline bằng QToolButton, ghi nhớ trạng thái bằng QSettings; không tạo lại widget.
- Bỏ cập nhật toàn bộ dữ liệu timeline khi đóng; lên lịch cập nhật khi mở. Các tác vụ nền đã chạy không bị hủy khi đóng, và cập nhật vị trí phát vẫn hoạt động.
- Bố cục gộp kiểu chữ, màu, viền, bóng, karaoke; tự ngắt hàng, giữ độ rộng tự nhiên có giới hạn, không kéo giãn để lấp chỗ trống.
- Giữ kết nối preview, font popup giới hạn, màu karaoke ẩn theo trạng thái; cập nhật hướng dẫn.

## Kiểm thử
........s............................................................    [100%]
68 passed, 1 skipped in 1.66s

Các nhóm: RC91, RC89, RC88, RC87, workspace static, RC67, timeline math, RC86, RC85, RC84, RC81, RC80. Kiểm tra cú pháp compileall và ZIP CRC được thực hiện khi đóng gói.

## Chưa nghiệm thu
- Không có PySide6 trong môi trường thực thi: kiểm thử geometry Qt offscreen bị skip. Kiểm thử bố cục thuần Python sử dụng kích thước giả lập 320–1920 logical px; chưa đo bố cục ứng dụng thật trên Windows/DPI.
- Không có benchmark inference, chưa chạy toàn bộ test suite hay đóng gói Portable Offline.
- Không thay đổi Gemini. Full Context, Adaptive Batch, Web Bridge, tối ưu audio cache xuyên engine và các hạng mục RC89 tồn đọng vẫn chưa hoàn thành.
