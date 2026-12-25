# RC1082 — Unified Recognition Convergence (ứng viên mã nguồn)
Nền RC1081, không thêm model, không tăng giới hạn AI mặc định. Version 18.0.264rc1082.

## Phạm vi đã triển khai
- Tách thống kê vùng dưới 80ms, 80–199ms, >=200ms; giữ tổng mẫu chính xác kể cả khi báo cáo giới hạn 256 dòng. Bản đồ không có/trống/sai được cảnh báo riêng.
- Cùng hàm phân phối vùng dư cho hội tụ ASR và báo cáo chất lượng cuối; tính độ dài vùng liên tục trước khi phân mảnh theo nguyên nhân. Giữ ưu tiên kiểm tra PCM, ngân sách, timecode và độ tin cậy; không coi phủ VAD là đủ chữ.
- Giữ cửa sổ đối chứng hoãn theo loại discovery và confirmation: khi đã phủ chỉ loại discovery khỏi ngân sách; confirmation chuyển sang nghe kiểm chứng. Đối chứng không khả dụng/chưa bật là bằng chứng cần duyệt, không hứa có checkpoint thực thi. Sau Hybrid tính lại trạng thái trên cue cuối.
- So timecode giữa mọi cặp view có cùng chữ, thay vì chỉ so với view đầu. Tránh gọi CTC khi toàn cửa sổ PCM bằng 0; vẫn kiểm tra phần PCM đích sau căn chỉnh. Không thay đổi output hợp lệ trong benchmark hồi quy RC1081.
- Hoàn thiện phụ đề nhận hướng dẫn từ ASR ràng buộc chữ, mốc, vai, karaoke, nguồn và bản đồ bằng dấu vân tay; chỉ là tư vấn, không gọi model, không tự áp dụng. Sửa bảng/nguồn/bản đồ làm hướng dẫn cũ hết hiệu lực. Phiên duyệt tập trung đang hoạt động vẫn ưu tiên.
- Thêm nghe vùng cần kiểm tra, phân trang 200 vùng; toàn bộ vùng VAD chưa phủ theo ms kể cả <100ms, kèm tối đa 256 cửa sổ ASR chưa xác minh (có báo tràn). Nghe kèm ngữ cảnh 250ms mỗi phía, không sửa timecode. Cửa sổ phục hồi hiện có Chọn tất cả/Bỏ chọn; không ép ASR vùng quá ngắn. Nghiệm thu kỹ thuật không bỏ qua vùng ngắn.
- Giữ các kiểm tra nguồn và khóa vai, giao dịch công bố, giới hạn phục hồi, hủy/checkpoint hiện có; không thay đổi thuật toán phân vai/TTS, không thêm tab.

## Kiểm tra
- VERIFY_RC1082.bat --baseline "D:\RC1081\VNVoice" (baseline nguyên bản); BENCHMARK_RC1082.bat --baseline "D:\RC1081\VNVoice".
- VERIFY_RC1082_FULL.bat; xem scripts/production_acceptance.py --help để chạy thử model, DPI, toàn bộ pytest trên máy đích.
- reports/rc1082/acceptance.json, benchmark.json, logs, change_manifest.json.
- Chỉ là ứng viên mã nguồn: môi trường Linux Python 3.12, không có PySide6/pytest/model thật. Không chứng nhận đầy đủ hồi quy, Windows/DPI, chất lượng CER/WER, tốc độ/RAM thực hoặc Portable Offline. Không tự nhận đã hoàn thành toàn bộ lộ trình RC1082–1092. Hệ điều phối engine và checkpoint đặc thù vẫn tồn tại; chưa hợp nhất hoàn toàn mọi worker/engine.
