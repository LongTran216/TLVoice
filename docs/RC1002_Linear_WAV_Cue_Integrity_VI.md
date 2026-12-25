# RC1002 – Kiểm chứng tính toàn vẹn WAV lồng tiếng

RC1001 chỉ đối chiếu số frame khai báo với số frame giải mã cho WAV PCM16. Với PCM24, PCM32, Float hoặc Double bị cắt cụt, libsndfile có thể trả về số frame ngắn hơn và FFmpeg có thể chuẩn hóa thành WAV hợp lệ nhưng mất phần cuối lời thoại.

RC1002 kiểm tra kích thước chunk data, số byte trên frame và biên RIFF/RIFX cho WAV/WAVEX PCM_U8, PCM_16, PCM_24, PCM_32, FLOAT, DOUBLE. Chỉ đọc header chunk và seek qua metadata, không đọc toàn bộ payload để kiểm tra kích thước. Áp dụng trước chuẩn hóa clip TTS và khi xác minh âm thanh. Không thay đổi ngưỡng âm lượng, tốc độ, model, cơ chế căn chỉnh hoặc cache. Các tệp không thuộc định dạng tuyến tính nêu trên vẫn theo xử lý cũ; RF64 không thuộc phạm vi. Không kiểm chứng nội dung ngôn ngữ hoặc hỏng dữ liệu vẫn có đúng kích thước.

Kiểm thử: 111 bài hồi quy chọn lọc đạt trong 22,34 giây; 19 bài trực tiếp cuối đạt trong 1,01 giây (17 bài đã nằm trong hồi quy; hai bài metadata/endian bổ sung sau). Dữ liệu tổng hợp WAV thật, FFmpeg thật trong kiểm thử tích hợp, TTS giả lập. Kiểm chứng tạo lại riêng câu lỗi và bảo toàn tệp xuất trước khi từ chối đầu vào. Không benchmark model thật, WER/DER, RAM, Windows/Qt/DPI hoặc toàn bộ suite. Đây là nâng cấp bảo vệ chất lượng đầu ra, chưa phải hoàn thiện toàn bộ hệ thống.
