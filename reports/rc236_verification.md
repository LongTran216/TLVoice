# RC236 – Acceptance & Verification Intelligence

Nguồn: RC236 Recovery And Process Hardening ZIP. Giữ version 18.0.6rc236, không thêm dependency. Bản sửa chưa đóng gói của lượt trước không có trong runtime; các thay đổi dưới đây được triển khai lại từ ZIP.

- Production acceptance schema 3: kiểm tra JUnit từng shard hoặc toàn suite, thiếu bằng chứng/test skip/lỗi => incomplete; kiểm tra tổng số case và trạng thái nhất quán.
- DPI smoke bổ sung 175%, kiểm tra 5 mức, ghi vào thư mục báo cáo riêng của đợt nghiệm thu; workspace dùng VNVOICE_DATA_DIR tạm độc lập.
- Xóa PYTEST_ADDOPTS/PYTEST_PLUGINS khỏi môi trường probe; fingerprint SHA-256 trước/sau cho mã nguồn, test, script và cấu hình build thuộc phạm vi hàm source_fingerprint (không phải hash toàn bộ payload/model).
- release_certified luôn false: smoke không thay thế nghiệm thu model thật, chất lượng, DPI vật lý hoặc Portable Offline.
- Bổ sung 10 trường hợp test; cập nhật fixture cũ để cung cấp bằng chứng thay vì chỉ giả lập exit 0.

## Bằng chứng lượt này
- Nhóm RC236 và các test acceptance liên quan: 65 passed, 1 skipped (Windows-only), 11.19 s. Sau khi mở rộng phạm vi fingerprint ra script gốc: 30 passed, 0.43 s ở nhóm liên quan trực tiếp.
- Compileall src/scripts: đạt.
- Full suite bị timeout giới hạn thực thi 200 giây; log dừng sau 25%, không có JUnit cuối. Không xác nhận full suite đạt; kết quả 2499 pass của bản Hardening trước chỉ là lịch sử.
- Linux/Python 3.13.5, thiếu PySide6; chưa nghiệm thu Windows/Python 3.11, Job Object thật, DPI, inference model thật, Portable Offline. Không có benchmark tăng tốc AI mới.

## Windows
Chạy VERIFY.bat, VERIFY_GUI.bat, VERIFY_DPI.bat. Sau đó VERIFY_PRODUCTION.bat --output reports\rc236_acceptance_new --tests --models --speech "D:\sample.wav". Thư mục output phải chưa tồn tại. Có thể thêm --test-shard-size 20 để chia test thành các nhóm, timeout áp dụng từng probe. Báo cáo acceptance.json là smoke evidence, không phải chứng nhận phát hành. Chưa chuyển RC237.
