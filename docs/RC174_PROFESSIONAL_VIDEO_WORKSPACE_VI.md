# RC174 – Professional Video Workspace

- Waveform: tính peak PCM theo khối bằng NumPy, kết quả bằng thuật toán cũ; dùng RAM theo khối, không nạp toàn bộ audio. Giữ tổng quan ngoài vùng chi tiết khi pan/zoom. Không lưu cache RAM cho thumbnail thiếu hoặc waveform rỗng; có thể thử lại khi đổi vùng xem.
- Proxy: nút Proxy trên thanh xem trước tạo file MP4 riêng, H.264 960×540 tối đa, AAC nếu có audio, giới hạn CPU theo budget nền. Kiểm tra metadata, giải mã toàn bộ proxy, kiểm tra chữ ký nguồn, công bố không ghi đè bằng hard link cùng thư mục. Xem trong cửa sổ độc lập. Không thay nguồn dự án, không dùng proxy cho nhận dạng, timecode hay xuất. Hệ thống file không hỗ trợ hard link sẽ báo lỗi, không ghi đè. Chưa xác minh chính xác timecode từng frame, VFR, SAR khác 1, xoay video, nhiều track, proxy switching/cache tự động; chưa được coi là Proxy Editing hoàn chỉnh.
- Tính năng thử nghiệm trước giữ nguyên mặc định. Không thay đổi engine TTS/ASR/Sherpa.
- Nghiệm thu: chạy VERIFY.bat trên Windows, thử kéo timeline trong khi tải waveform, tạo proxy mới (không chọn file đã tồn tại), kiểm tra nguồn và audio xuất không đổi. Xem reports/RC174_VALIDATION.md. 
