# RC621 – TTS Evidence Binding

- Báo cáo ASR mới có audio_signature (đường dẫn và metadata file), kiểm tra trước khi dùng làm căn cứ phục hồi. Bằng chứng cũ không tiêu tốn ngân sách retry; vẫn giữ cảnh báo. Báo cáo cũ thiếu trường này được hỗ trợ tương thích.
- Sau khi thay thế audio Tạo giọng, cập nhật signature theo file đã công bố. Kiểm chứng chọn lọc từ chối báo cáo toàn văn không còn khớp trạng thái file.
- Lồng tiếng kiểm tra trạng thái bản gốc trước/sau kiểm chứng, và ứng viên trước/sau ASR, không chọn ứng viên nếu phát hiện thay đổi.
- Ứng viên phục hồi Tạo giọng phải đạt kiểm tra tín hiệu ngay cả khi tắt verify_signal; ứng viên im lặng không được đưa vào ASR lần hai.
- Không đổi engine, không tải model mới, không cắt khoảng nghỉ hay chỉnh timecode. FP32 và các cờ thử nghiệm giữ nguyên.
- Metadata không phải bằng chứng mật mã hay khóa ghi đồng thời tuyệt đối; chưa có benchmark model thật hoặc GUI Windows 11. Chưa giải quyết toàn diện INT8, cache thử nghiệm, phát âm. Kiểm thử chọn lọc: reports/rc621_selected_tests.log.
