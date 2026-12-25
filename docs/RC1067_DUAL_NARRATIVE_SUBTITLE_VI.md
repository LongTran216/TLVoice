# VNVoice Studio RC1067 — Narrative Engine 2.9 & Short Context ASR
Phiên bản nội bộ: 18.0.249rc1067. Kế thừa RC1066 Narrative Engine 2.8.
**Ứng viên mã nguồn**; chưa phải bản phát hành Portable Offline đã nghiệm thu toàn bộ.

## 1. Phân vai truyện dài

- Bổ sung các dấu hiệu tác giả xác định chủ thể của lượt trước: nghe X nói vậy, X nói chưa hết lời, lời tường thuật sau câu và phát ngôn lặp đúng số lần/từ nguyên văn. Chỉ bổ sung gợi ý cho vai chưa biết; giữ nguyên vai đã có, vai xác nhận và nội dung.
- Ngữ cảnh AI giữ phần lời dẫn sát đầu/cuối nhóm khi hàng dẫn dài bị bỏ bởi giới hạn context. Không cắt đối tượng mục tiêu. Nếu phải trích một phần hàng dẫn, kiểm chứng offset theo nguyên văn, mask cả hàng dẫn trước khi trích để tránh nhầm lời được trích với lời dẫn. Nếu hàng chứa ranh giới cảnh, chỉ dùng phần thuộc phía cảnh hiện tại. Giảm ngữ cảnh bổ sung nếu model báo quá context; không làm mất mục tiêu.
- Khi ngân sách nhỏ hơn hai lượt/cảnh cho toàn truyện: ưu tiên nhóm chứa nhiều câu chưa xác định/chưa rõ tên nhất. Theo thứ tự truyện trong đợt ưu tiên nếu bật bộ nhớ theo thứ tự; giữ tất cả nhóm còn lại cho checkpoint và lượt sau. Khi đủ ngân sách toàn truyện, giữ thứ tự ban đầu.
- Chọn các target cụ thể chỉ kiểm chứng đúng các target được chọn. Hàng khác vẫn có thể xuất hiện như ngữ cảnh, không bị gán vai ngoài yêu cầu.
- Cập nhật nhãn Engine 2.9 và mô tả chế độ ưu tiên; kết nối lựa chọn đọc theo thứ tự với quy trình Engine 2.9.
- Gợi ý AI hai lượt vẫn không phải xác nhận thủ công. Model Qwen phải nạp thật để đánh giá chất lượng.

### A/B nguyên văn người dùng Test(2).zip
637.185 ký tự, 5.949 đoạn, 2.596 lời thoại/suy nghĩ. Hai tiến trình ở mỗi bản, chạy xen kẽ; SHA256 và offsets nguyên văn giữ nguyên.
- Vai có tên: 935 → 939 (+4); vai tạm 12 → 12; chưa xác định 1.649 → 1.645; không đổi vai cũ.
- Hai tập tham khảo 26 và 89 câu do trợ lý gán nhãn: 18/26 và 56/89 khớp ở cả hai bản. Không tăng độ khớp trên các tập này, không được coi là benchmark độc lập.
- Kế hoạch 40 lượt ở 8K: 112 → 211 mục tiêu chưa rõ vai hoặc vai tạm; ở 4K: 22 → 80. Với 100 lượt ở 8K: 276 → 475.
- Đưa thêm lời dẫn sát cạnh vào 31 nhóm 4K, 8 nhóm 8K; tổng số quan hệ câu–lời dẫn liền kề có trong ngữ cảnh tăng 3.139 → 3.171 (4K) và 3.184 → 3.192 (8K). Đây là số liệu lập kế hoạch, không phải kết quả Qwen.

## 2. Nhận dạng phụ đề

Áp dụng trong chế độ chọn lọc có quét bù (adaptive/batch/balanced + phủ lời + quét bù vùng trống, tùy cấu hình đang khả dụng).
- Lập vùng VAD chưa được phụ đề bao phủ từ 120ms đến dưới 600ms. Trước đây vùng dưới 200ms bị hoãn; vùng 200–600ms thường được giải mã riêng trước rồi đối chứng ngữ cảnh.
- Mỗi lõi được mở rộng ngữ cảnh tối đa 0,6s mỗi phía, nhóm các ngữ cảnh gần nhau tối đa 3s. Các lõi giữ độc lập; reuse chính xác PCM+options khi trùng ngữ cảnh.
- Hai lượt giải mã thiết lập khác nhau. Chỉ chiếu **từ nguyên vẹn** với timecode gốc nằm trong lõi; loại giả thuyết có từ cắt qua lõi, thiếu word timestamps, dữ liệu từ không khớp câu, độ tin cậy từ dưới 0,65, xung đột thời gian hoặc văn bản. Sai lệch ranh giới giữa hai lượt tối đa 80ms.
- Giữ nguyên câu hiện có; không tự ghép vào câu bên cạnh, không chồng timecode, không tạo từ/timestamp giả. Đồng thuận từ cùng mô hình là bằng chứng heuristic, không phải chân lý.
- Ưu tiên gap thường và câu yếu trước vùng ngắn để tránh chiếm ngân sách; ngân sách call/audio/wall-time hiện có vẫn áp dụng. Vùng chưa thống nhất/thiếu ngân sách chuyển báo cáo và cổng kiểm chứng độc lập nếu có; phần VAD còn lại từ 120ms tiếp tục vào hàng chờ. Đuôi VAD nhỏ được ghi riêng, không suy ra chắc chắn có lời.
- Thêm các chỉ số vùng ngắn vào báo cáo và hướng dẫn nghe đối chiếu. Điều kiện chuẩn không bật quét bù vẫn giữ chính sách cũ.
- Tăng kiểm tra hình học word evidence đối với pipeline phục hồi chọn lọc, kể cả cứu từng câu.

### A/B replay trên PCM video người dùng
FFmpeg giải mã thực tế 356,426s, mono 16kHz. ASS có 60 cue; 5 cue ngắn không chồng (350–550ms) được che có chủ đích. ASS dùng như oracle tọa độ; provider kịch bản trả text/từ/timecode mô phỏng ở ngữ cảnh và trả rỗng khi giải mã riêng lõi. Không chạy VAD/Whisper thật; chưa xác nhận ASS cùng ngôn ngữ và đồng bộ hoàn toàn với MP4.
- Bản cũ 0/5, mới 5/5 cue replay khôi phục; giữ nguyên 55 cue còn lại, không chồng timecode.
- 10 lượt giải mã kịch bản ở mỗi bản; âm thanh đưa vào decoder tăng 10,48s → 16,48s. Đây là đánh đổi chất lượng ngữ cảnh; **chưa có bằng chứng tốc độ Whisper thật tăng**.
- Hai lõi gần nhau trong kiểm thử đơn vị sử dụng chung một cửa sổ, chỉ hai lượt thay vì hai cặp lượt riêng lẻ.
- Mức bao phủ tọa độ tham chiếu trong replay vẫn chưa hoàn toàn: 7.168 mẫu VAD oracle còn ngoài từ đã chiếu. Không diễn giải như số từ thiếu thực tế.

## 3. Chạy và nghiệm thu trên Windows 11 CPU RAM 16GB
Giải nén thư mục mới, không ghi đè dự án hoặc model. Dùng môi trường Python 3.11 và model đang có; không cần loại model mới cho thuật toán này. Source ZIP không chứa Python, FFmpeg hay trọng số mô hình.
- Chạy `VERIFY_RC1067.bat` (21 kiểm thử stdlib unittest, NumPy hiện có). `VERIFY_RC1067.bat --full` chạy thêm hồi quy pytest của RC1066 và nhóm ASR; cài pytest theo cấu hình dự án nếu thiếu.
- Chạy `RUN.bat` hoặc launcher VNVoice hiện có.
- Truyện: Đọc hiểu & phân vai AI, context 8K / chế độ RAM tự động; dùng checkpoint. Kiểm thử ngân sách 40 hoặc 100 trước; đối chiếu gợi ý chưa chắc chắn. Với ngân sách đủ, toàn truyện vẫn đọc theo thứ tự.

Ví dụ chạy lại benchmark (thay đường dẫn):
```bat
BENCHMARK_RC1067_STORY.bat "D:\Test(2).zip" "D:\VNVoice_RC1066_Narrative_Engine28_Source_Turn_Candidate.zip" --runs 2 --output "D:\story.json"
BENCHMARK_RC1067_SUBTITLE_REPLAY.bat "D:\video.mp4" "D:\Ho.ass" "D:\VNVoice_RC1066_Narrative_Engine28_Source_Turn_Candidate.zip" --output "D:\replay.json"
BENCHMARK_RC1066_ENGINE2.bat "D:\Test(2).zip" --reference 89 --budget 100 --context 8192 --output "D:\real-qwen.json"
```
Lệnh cuối dùng Qwen thật nếu model được cài; các nhãn tham khảo không đưa vào prompt. Nếu cần FFmpeg cho replay, truyền `--ffmpeg "D:\ffmpeg\bin\ffmpeg.exe"`.

Benchmark Whisper thật: sử dụng SRT chuẩn đã nghe và xác nhận trùng ngôn ngữ, trùng video. Chạy cùng cấu hình trên cả hai source, cùng model và FFmpeg, cùng máy. Khi chạy baseline sử dụng harness RC1067 và biến VNVOICE_BENCHMARK_ROOT trỏ thư mục source RC1066. Các thư mục output phải chưa tồn tại.
```bat
set "VNVOICE_BENCHMARK_ROOT=D:\RC1066\VNVoice"
BENCHMARK_RECOGNITION.bat run "D:\video.mp4" "D:\gold.srt" "D:\baseline-run" --model medium --language vi --mode adaptive --recall --rescan-gaps
set "VNVOICE_BENCHMARK_ROOT="
BENCHMARK_RECOGNITION.bat run "D:\video.mp4" "D:\gold.srt" "D:\candidate-run" --model medium --language vi --mode adaptive --recall --rescan-gaps
BENCHMARK_RECOGNITION.bat compare "D:\baseline-run\report.json" "D:\candidate-run\report.json"
```
Thay `--language vi` bằng ngôn ngữ lời nói thật. Không sử dụng phụ đề bản dịch làm gold ASR nếu nguồn thoại khác ngôn ngữ.

## 4. Trạng thái nghiệm thu
Môi trường kiểm tra Linux Python 3.12, NumPy và FFmpeg, không có pytest, PySide6 hoặc model Qwen/Whisper. Đã chạy 21 kiểm thử mới, compileall nguồn/script/test, A/B offline với truyện và replay trên PCM thực.
- Chưa chạy toàn bộ hồi quy pytest; chưa nghiệm thu Windows UI/DPI, runtime Python 3.11, audiobook/TTS, độ chính xác Qwen/Whisper thật, WER/CER, thời gian/RAM model thật. Không công bố bản ổn định hoặc cải thiện độ chính xác toàn truyện.
- Lần nâng cấp này tập trung vào phân bổ ngân sách AI có hiệu quả đo được và phục hồi từ ngắn bằng ngữ cảnh có ràng buộc; không thay đổi TTS, dịch, diarization, xuất video hay các model.
