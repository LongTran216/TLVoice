# RC612 – Audio Export Streamlining

- Ghép audio chỉ probe metadata một lần cho từng đường dẫn và chữ ký nguồn trong một lần xuất. Thứ tự và số lần lặp giữ nguyên.
- Với nguồn hỗn hợp, chỉ chuẩn hóa một lần cho mỗi đường dẫn/chữ ký cần chuyển đổi. Không chia sẻ dữ liệu giữa dự án.
- WAV tốc độ 1×, mono/stereo: sau chuẩn hóa PCM16, ghép trực tiếp theo block, không gọi FFmpeg lần cuối. Đa kênh, MP3/FLAC/OGG và thay đổi tốc độ giữ đường encoder cũ.
- Giữ kiểm tra nguồn thay đổi, hủy, xác thực thời lượng và xuất nguyên tử. Không thay đổi cache thử nghiệm hoặc engine FP32.
- Đối chứng thực bằng FFmpeg: [16k, 24k, 24k, 24k, 16k] xuất WAV giảm 4 lượt FFmpeg xuống 1; MP3 giảm 4 xuống 2. Giữ đủ 20.000 mẫu ở 16 kHz với mẫu 0,25 giây mỗi đoạn. Đây là giảm số tiến trình, không phải benchmark tăng tốc tổng thể.
- 26 kiểm thử audio/media và 284 kiểm thử chọn lọc đạt; hai nhóm có giao nhau. Chưa nghiệm thu Windows GUI, VieNeu/Whisper thật hoặc toàn bộ bộ test. Chưa xử lý các cache thử nghiệm hoặc tự động chọn INT8.
