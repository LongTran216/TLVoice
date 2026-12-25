# RC197 – Intelligent Batch Production
- TTSMemoryPause được truyền nguyên kiểu qua batch; lưu paused và pause_reason=memory trước khi dừng, không thử video tiếp theo khi RAM thấp. Manifest production cũng ghi paused.
- Tiếp tục hàng loạt thủ công sau khi giải phóng RAM. Các đầu ra hoàn tất vẫn được kiểm tra chữ ký như RC196; không tạo lại nếu hợp lệ.
- Xác thực cấu trúc hàng đợi trước khi chạy; xóa chữ ký hoàn tất cũ khi thử lại, không xóa file đầu ra.
- Giới hạn tiến trình con trong 0–99% của mỗi video trước khi commit.
- Không đổi model, chất lượng TTS, ngưỡng RAM, cấu hình mã hóa hay khóa checkpoint.
- Tồn đọng: tự phục hồi tự động, điều phối xuyên tiến trình, Portable Worker, nghiệm thu model thật, GUI Windows, full suite; các tồn đọng RC188–196 khác giữ nguyên. Không khẳng định mức giảm RAM hoặc tăng tốc.
