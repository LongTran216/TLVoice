# RC848 – Quiet Speech Discovery Reliability

RC847 `quiet_islands()` tham chiếu `min_ac_rms` chưa định nghĩa. Khi cửa sổ có tín hiệu đủ lớn, hàm có thể phát sinh NameError trong quét Speech-First và scan_gaps_pcm. Sửa bằng ngưỡng AC RMS 0.0015, sử dụng AC RMS cho độ tương phản và giữ RMS tuyệt đối dưới 0.012. Giữ cửa sổ 100 ms, tối thiểu 200 ms, độ tương phản 5 lần, không đổi PCM. Không xem DC thuần là nguồn tương phản hoặc ứng viên. Các vùng ứng viên vẫn cần VAD xác nhận. Không thay đổi ngân sách VAD.

## Kiểm thử
207 kiểm thử chọn lọc RC820–848, RC142, RC147, RC358, RC748, Linux, 5.11 s. 4 test mới: phân biệt tone yếu và DC, DC lớn không tạo tương phản, tone yếu có offset nhỏ, tích hợp rescue_regions với gate mô phỏng. Các test RC358 bao gồm scan_gaps_pcm với WAV tổng hợp và ngân sách. Cache các family gap-packed-v2, gap-independent-v2, lyrics-gap-v2 được nâng epoch thận trọng vì phát hiện vùng thay đổi.

## Giới hạn
Ngưỡng AC là heuristic chưa hiệu chỉnh theo lời nói thật. Không phải bộ phân loại lời nói, không khử nhạc, không triển khai forced alignment đa ngôn ngữ. Không benchmark ASR hoặc Windows GUI, chưa full suite. Không đổi Preview hoặc model.
