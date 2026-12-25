# RC915 – Bằng chứng chiến lược khi tiếp tục tác vụ

Checkpoint lưu thêm route trong checksum, tương thích API và dữ liệu cũ. Khi đọc lại, chỉ route thuộc danh sách engine được dùng để xếp lịch. Checkpoint cũ không có route chỉ được khôi phục khi đã chuẩn bị đối chứng PCM; không tăng lượt ASR. Kết quả cache không được tính như lượt suy luận mới. Giữ ngân sách và yêu cầu duyệt lời thoại RC912.

Kiểm thử chọn lọc: 243 đạt, 1 bỏ qua. Ba ca mới kiểm tra API cũ, tiếp tục sau hết ngân sách, và khôi phục checkpoint cũ. Chưa benchmark model thật hoặc Qt Windows. Chưa hợp nhất hoàn toàn ASR–VAD–CTC.
