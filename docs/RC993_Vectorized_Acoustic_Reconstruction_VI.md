# RC993 – Vectorized Acoustic Reconstruction

Kế thừa RC992 (18.0.181rc993). Tối ưu overlap-add của bộ giảm nhiễu nền ổn định với cửa sổ 512 mẫu, hop 256. Ghép hai nửa khung theo thứ tự cộng cũ, tính bình phương cửa sổ một lần, không đổi ngưỡng, FFT, gain hay timecode. Không sửa PCM nguồn. Thay vòng lặp Python bằng phép toán NumPy theo khối; có thể tăng bộ nhớ tạm cho phép nhân khối, chưa đo RSS. Không thêm dependency/model.

Kiểm thử: 5 trường hợp mới, 44 kiểm thử chọn lọc và 71 hồi quy mở rộng (có trùng). Benchmark 15 cặp trên tín hiệu tổng hợp 12 giây: 10.895 ms -> 8.834 ms (1.233x), Float32 giống từng phần tử. Báo cáo trong reports/rc993*.log. Không phải benchmark ASR/DER/WER, chưa nghiệm thu Windows/Qt/DPI/toàn bộ suite hoặc dữ liệu hội thoại thật. Không tuyên bố cải thiện chất lượng nhận dạng.
