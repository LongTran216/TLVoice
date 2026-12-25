# RC568 – Experimental Feature Consolidation (candidate)
Nền: ZIP RC567. Không thêm model hoặc thư viện.

- GUI không khôi phục Q8 v2 và sửa cụm từ QSettings cũ hoặc biến môi trường; chỉ dùng khi người dùng chủ động chọn trong phiên. CLI và production API giữ cấu hình có chủ đích để không phá vỡ batch cũ.
- Sửa cụm bị bỏ chọn và ẩn khi số người nói khác 0; khi chuyển về tự động, không tự bật lại. Q8 v2 bị đặt về v1 nếu không cần phân tích chất giọng. Preset phân vai đặt lại cả hai tùy chọn thử nghiệm.
- Chặn tác vụ phân vai khi hàng đợi bận trước khi lấy signature, kiểm tra hash model (valid_model đọc toàn bộ file) hoặc engine. Không thay đổi thuật toán Sherpa hoặc TTS.
- Giữ model phụ trợ SenseVoice, Paraformer, Qwen, visual, Demucs, CTC và proxy. Không có đủ dữ liệu đối chứng thực để loại bỏ hay nâng chúng thành mặc định. Không đánh giá độ chính xác model bằng unit test.
- Cập nhật test RC263 vì yêu cầu mới thay thế hành vi khôi phục thử nghiệm lịch sử. Không xóa file test; giữ kiểm tra helper scope. Thêm test RC568 về reset, khởi tạo classifier, thứ tự guard.
- Chưa nghiệm thu GUI/DPI, CPU/RAM, chất lượng suy luận trên Windows 11. Kết quả test xem reports/RC568_TESTS.txt.

Hồi quy toàn bộ: 5043 đạt, 7 bỏ qua, 1 lỗi import AUDIT_STORY_QUALITY khi PYTHONPATH=src. Chạy lại với PYTHONPATH=.:src: 17 đạt, gồm test lỗi. Chưa chạy lại toàn bộ bằng đường dẫn đã sửa.
