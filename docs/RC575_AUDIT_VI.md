# RC575 – Intelligent Contextual Toolbar

## Thay đổi
- Timeline: đổi Lớp / tùy chọn thành Hiển thị, phân nhóm lớp cơ bản, phân tích lời thoại, điều hướng và biên tập. Giữ mọi hành động lớp, follow, reveal, snap và lock.
- Preview: gom nạp lại nguồn và Proxy vào menu ⋯; giữ QAction có setText để duy trì trạng thái Proxy ✓. Không đổi logic proxy.
- Menu chuột phải: bỏ quét toàn video trùng với Biên tập > Phục hồi lời thoại; giữ nhận dạng tại vị trí chuột.
- Không repaint, cập nhật range hay khởi động detail timer khi zoom không đổi; đồng bộ check state của lớp trước khi bỏ qua cập nhật không đổi.
- Đồng bộ kiểu menu với theme hiện có; không thay đổi thuật toán AI hoặc phụ thuộc.

## Kiểm thử
- 69 test chọn lọc đạt.
- 653 test mở rộng đạt, 2 bỏ qua, bao gồm nhóm chọn lọc; không cộng dồn.
- 10 trường hợp test RC575 mới.
- PYTHONPATH gồm thư mục gốc và src. Không chạy được hồi quy toàn bộ trong lượt này: lần khởi chạy với session bị môi trường từ chối.
- Không có PySide6, chưa nghiệm thu trực quan GUI, DPI hoặc Windows/model thực tế.

## Checklist Windows
- Mở menu Hiển thị ở theme sáng/tối, DPI 100/125/150/200%, kiểm tra tiêu đề nhóm, check state và không cắt chữ.
- Kiểm tra ẩn/hiện 6 lớp, lock subtitle, snap, follow, reveal; kéo phụ đề sau khi bật lại lớp.
- Kiểm tra zoom giới hạn 1x/64x, Vừa khung, pan, waveform và thumbnail.
- Mở Preview > ⋯, nạp lại nguồn, tạo/bật/tắt proxy, giữ vị trí phát; kiểm tra trạng thái Proxy ✓ trong menu và toàn màn hình.
- Kiểm tra Biên tập > Phục hồi lời thoại và menu chuột phải tại vùng trống; tìm kiếm Ctrl+F.
- Chạy VERIFY.bat và kiểm thử tích hợp trên Windows 11 CPU-only trước khi nghiệm thu Production.
