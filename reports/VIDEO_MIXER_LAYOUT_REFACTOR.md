# Video Mixer Layout Refactor

## Mục tiêu
- Thu gọn khu vực Video & Lồng tiếng.
- Chỉ hiện tùy chọn nâng cao khi cần.
- Giảm các hàng lặp và nhãn dài không cần thiết.

## Thay đổi
- `Mixer Pro khi xuất (ducking, LUFS, limiter)` -> `Bật Mixer Pro`.
- Ẩn toàn bộ tùy chọn Mixer Pro khi chế độ âm thanh không phải `mix`.
- Ẩn toàn bộ tùy chọn Mixer Pro khi chưa bật `Bật Mixer Pro`.
- Gộp trường `Nhạc nền`, nút duyệt file và `Âm lượng` vào một hàng.
- Chuyển 3 hàng `Mute/Solo` riêng lẻ thành một bảng gọn theo cột Track / Mute / Solo.
- Đổi nút `Nghe thử Mixer Pro` thành `Nghe thử bản trộn` và đặt trong nhóm Mixer Pro.

## Giới hạn
- Chưa đổi workflow xử lý âm thanh.
- Chưa nghiệm thu trực tiếp trên Windows/PySide6 trong môi trường hiện tại.
