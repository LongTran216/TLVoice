# RC847 – Tăng cường tín hiệu yếu sau giảm nhiễu

Kế thừa RC846. Sau giảm nhiễu phổ ổn định, nếu gain toàn cục không được áp dụng, tính RMS AC của các khối 100 ms đầy đủ. Ước lượng nền dư bằng phân vị 20%; yêu cầu RMS AC của mỗi khối ứng viên >= max(0.0015, 3*nền dư). Giữ giới hạn 300 ms, gain tối đa 2x, fade 50 ms và các ràng buộc peak RC845. Chỉ xử lý bản sao ASR, không đổi timecode hoặc PCM nguồn. Không áp dụng thêm gain cục bộ khi đã gain toàn cục.

## Kiểm thử
- 188 test chọn lọc RC820–847 và RC673, 4.46 s, Linux.
- Fixture 4 s, nhiễu Gaussian seed 847, tone 500 Hz lớn và tone 700 Hz yếu. RMS nền (0–750 ms): 0.00397630 -> 0.00298693 (giảm 24.88%). RMS vùng yếu (2100–2500 ms): 0.01812801 -> 0.01792135 sau giảm nhiễu -> 0.03584269 sau gain. RMS vùng lớn (1100–1875 ms): 0.28290102 -> 0.28289658 -> 0.28289658.
- Kiểm thử từ chối khuếch đại vùng chỉ chứa nhiễu; bảo toàn vùng ngoài ứng viên, số mẫu, dtype và PCM gốc.

## Giới hạn
Phân vị 20% và hệ số 3 là heuristic chưa hiệu chỉnh trên lời thoại. Không phải bộ phân loại lời nói, không tách nhạc, có thể khuếch đại nhiễu biến thiên hoặc bỏ qua giọng rất yếu. Gain không làm tăng SNR nội tại trong cùng vùng. Chưa có benchmark ASR thật, Windows GUI, hoặc full suite. Không đổi Preview, Forced Alignment. Cache các family gap-packed-v2, gap-independent-v2, lyrics-gap-v2 được nâng epoch; có thể cần suy luận lại.
