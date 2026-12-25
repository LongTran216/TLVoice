# RC155 – Hướng dẫn và thiết kế

## Lồng tiếng: tự xử lý câu vượt 1,30×

Lỗi được báo trước đó xuất phát từ giới hạn của chế độ An toàn: độ dài audio sau phục hồi lớn hơn khung từ mốc bắt đầu câu tới mốc bắt đầu câu kế tiếp (hoặc cuối video). Các tỷ lệ ví dụ 2,59/1,44, 2,63/1,58, 1,43/0,56 đều dưới 3× nhưng vượt 1,30×.

Trong Biên tập video, tại Căn khớp timecode chọn **Thông minh · tự cứu câu dài (≤ 3×)**. Đây là lựa chọn mặc định mới trên giao diện; nếu đang dùng thiết lập An toàn, chọn lại chế độ Thông minh. Bản cũ/thiết lập chọn rõ An toàn vẫn giữ hành vi nghiêm ngặt 1,30×. Quy trình Xử lý tự động truyền chế độ đã chọn vào render. API cũ mặc định custom không thay đổi.

1. Tạo hoặc lấy đoạn TTS từ cache hợp lệ, đo thời lượng thực.
2. Với câu vượt 1,30×, bỏ phần đệm số bằng 0 ở hai đầu; rút khoảng lặng số nội câu dài, giữ lại các khoảng nghỉ tối thiểu. Không cắt mẫu PCM khác 0 ở bước này.
3. Nếu còn vượt 1,60× và câu tách được theo dấu ngắt an toàn, thử tối đa một phương án tạo lại theo 2–4 cụm giữ nguyên toàn văn. Chỉ nhận đoạn ngắn hơn đã qua kiểm tra WAV. Tái dùng cache phương án hợp lệ nếu có.
4. Tính tốc độ tối thiểu cho từng câu, giới hạn cứng 3× tương đối với tốc độ đọc người dùng đã chọn. FFmpeg atempo ghép chuỗi với mỗi bộ lọc không quá 2×, thử căn lại có giới hạn nếu audio đo thực tế còn vượt khung.
5. Ghép theo mốc bắt đầu gốc, kiểm tra xung đột và dung lượng audio thực tế. Không ghi đè đầu ra cũ nếu không thể tạo track đúng điều kiện. Không xóa cache giọng chỉ vì vượt thời lượng.
6. Khi hoàn tất, báo cáo các câu có tốc độ thực trên 1,30×, giá trị cao nhất và thông tin căn chỉnh từng câu trong Trung tâm báo cáo chất lượng. Dùng Kiểm tra thời lượng TTS để xem trước. Câu tốc độ cao cần nghe lại; thời lượng khớp không chứng minh độ tự nhiên hay chính xác từng âm tiết.

Giới hạn: không tự dịch lại, không thêm thời gian video, không dịch chuyển mốc bắt đầu. Với câu cần trên 3×, hai câu bắt đầu trùng nhau, kiểm chứng ASR/TTS thất bại hoặc FFmpeg vẫn không thể fit, vẫn phải rà soát câu/timecode. Chất lượng VieNeu thật chưa được nghiệm thu.

## OCR Foreground – thử nghiệm

Trong Nhận dạng chọn Hybrid (Trung) và chất lượng Thông minh, bật **OCR theo nét chữ trắng viền tối (thử nghiệm)**. Chỉ hiện tùy chọn khi phù hợp. Không bật cho chữ nhiều màu, nền sáng, hoặc khi cần độ chính xác tối đa chưa được benchmark. Các cấu hình cũ không thay đổi.

- Giữ lưới 8 FPS, không bỏ giải mã mẫu. Hai ngưỡng sáng 160/210, yêu cầu vùng sáng đủ lớn nhưng không quá rộng và có hỗ trợ viền tối. So khớp toàn bộ hai mặt nạ, không chỉ hash xấp xỉ.
- Gom các mẫu liên tiếp có cùng đặc trưng, tối đa 6 mẫu. OCR ảnh gốc ở đầu/cuối nhóm (ảnh byte-identical vẫn dùng exact cache). Nếu cùng chữ khác rỗng, cùng độ tin cậy ≥ 0,95 thì tái sử dụng nội mẫu. Nếu yếu/khác nhau, đọc lại từng mẫu. Khung thay đổi nét tạo nhóm riêng.
- Không chạy lại một OCR thứ hai vô điều kiện; batch OCR các mốc và fallback. Chế độ đối chiếu độc lập hoặc tiền xử lý outlined không dùng nhóm foreground mới.
- Giữ thứ tự mẫu, checkpoint phiên bản riêng, đếm foreground_reused riêng. Căn thời gian PTS ở các vùng được chọn vẫn dùng ảnh gốc và exact cache. Không đưa mẫu suy diễn vào cơ chế miễn xác minh ASR hoặc gợi ý VAD; kết quả Hybrid tiếp tục qua quy trình đối chiếu hiện có.
- Đặc trưng này là heuristic, không chứng minh nội dung không đổi. Không đảm bảo thấy chữ mờ/dưới ngưỡng hoặc sự kiện ngắn hơn lưới mẫu. Nếu endpoint không đồng thuận nhiều, overhead có thể tăng. Vì vậy đây là tùy chọn, không là thay thế bắt buộc.

Benchmark độc lập (trong thư mục VNVoice, đã cài môi trường, tham số ROI theo tỷ lệ x/y/w/h):

```powershell
.\BENCHMARK_RECOGNITION.bat run "D:\test\video.mp4" "D:\test\reference.srt" "D:\test\RC155-foreground" --method ocr --roi 0.08 0.70 0.84 0.29 --ocr-language chi_sim --ocr-profile foreground
```

Chạy lần khác với `--ocr-profile smart_hybrid` và thư mục kết quả mới. So sánh cùng video, phiên bản model, ROI, điều kiện tài nguyên và số lần lặp. CLI profile `foreground` cũng hỗ trợ manifest suite. Với Hybrid workspace-policy, profile Foreground chỉ có hiệu lực cùng adaptive. Đọc báo cáo trước khi coi là cải tiến tốc độ.

## Tồn đọng RC154

Telemetry thiếu tổng RAM hoặc RSS không còn làm hỏng admission. Nếu RAM khả dụng đo được vẫn dùng để bảo vệ 512 MiB, điều chỉnh luồng; trường thiếu hiển thị không có dữ liệu. Bốn test tạo nhạc thất bại trước đây đã được tái hiện và chạy lại thành công. Không thay backend nhạc.

## Phát hành và lộ trình

- Không thêm dependency. Mã nguồn đầy đủ, không chứa model/venv. Giữ các tính năng và tài liệu RC154.
- RC156 Adaptive Batch Recognition: benchmark trước khi bật batch mặc định, lựa chọn batch theo RAM và kiểm thử CER/WER; tiếp tục cải thiện Foreground dựa trên dữ liệu thật, và đánh giá giọng TTS tăng tốc cao. Các tồn đọng về model thật, Windows GUI, full suite, resume benchmark, worker isolation và unified evidence cache vẫn mở.
