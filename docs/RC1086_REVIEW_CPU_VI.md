# VNVoice Studio RC1086 • Kiểm chứng biên câu và khôi phục từ thiếu

Ngày 17/12/2026. Bản mã nguồn 18.0.268rc1086 dành cho kiểm thử. Chưa chứng nhận Windows 11, máy CPU 16 GB hay Portable Offline.

## Sử dụng trên Windows

1. Giải nén sang thư mục riêng, giữ bản cũ và dự án gốc. ZIP chứa mã nguồn, bộ kiểm thử, tài liệu và uv.lock. Cần Python 3.11 x64, uv, FFmpeg và model đã cài. Không có sẵn .venv, bộ cài phụ thuộc ngoại tuyến hoặc trọng số trong ZIP.
2. Dùng INSTALL.bat để cài vào thư mục vừa giải nén. Cài mới cần mạng nếu chưa chuẩn bị bộ nhớ đệm. Có thể dùng lại model phù hợp tại models/whisper/small hoặc models/whisper/medium. Thư mục phải chứa model.bin, config.json và tokenizer.json cùng các tệp đi kèm từ đúng bộ model. Không cần đổi model vì bản nâng cấp này. Tránh dùng uv sync trần vì có thể gỡ các nhóm phụ thuộc tùy chọn.
3. Chạy START_VNVOICE.vbs để mở không kèm console. Trong Video & Lồng tiếng, chọn Hội thoại, Whisper và ngôn ngữ gốc cụ thể. Nhận dạng trước khi dịch. Nếu dùng chế độ thích ứng, bật ưu tiên thu hồi lời thoại để sử dụng bước kiểm tra độ tin cậy từng từ.
4. Mở Hoàn thiện phụ đề. Phiên tự động ưu tiên vùng nghi thiếu, câu có ít chữ so với thời lượng lời nói và các dấu hiệu bất thường. Tối đa ba nhóm nội dung mỗi phiên, 32 câu và 120 giây giải mã mỗi nhóm kể cả đối chứng. Câu có timecode chồng nhau cần được xử lý riêng.
5. Để kiểm tra lại câu cụ thể, chọn câu và nhận dạng lại nguyên ngữ. Khi có dòng “Nghe”, lọc “Chỉ nghe đối chiếu”, chọn dòng và bấm “Nghe nguồn”. Dòng này không có bản sửa để áp dụng. Nút chọn toàn bộ chỉ chọn đề xuất có thể áp dụng. Duyệt trước khi lưu, kiểm tra track lồng tiếng nếu thay lời.

## Những thay đổi quan trọng

- Hợp nhất nguồn Adaptive Recovery Convergence có SHA-256 31c0cb90b492ae9c292f345c455cdef7a0c216034696d71c0b660ea27c2a2083 và Startup Fix. Đã kiểm tra trực tiếp khác biệt trong main.py liên quan đến DATA_DIR.
- Trước đây nếu mốc từ vượt biên câu, lần hai có thể tiếp tục giải mã cả phần đệm. Bản này đối chiếu riêng đoạn gốc trong câu. Nếu khớp bản gốc và hai lượt nhất trí, giữ nguyên cách viết. Lời lấn biên chỉ được dùng để đề xuất thay chữ khi hai phần đệm đều bằng 0 tuyệt đối, hai lượt khớp chữ, các mốc từ có tín hiệu, các từ đều giao câu và có xác suất từ 0,5 trở lên. Một mẫu khác 0 trong phần đệm đủ ngăn đường đề xuất đặc biệt này. Không sửa timecode để ép khớp.
- Trong nhận dạng thích ứng ưu tiên thu hồi, một từ dưới 0,35 nằm cạnh một từ có xác suất ít nhất 0,8 có thể kích hoạt kiểm tra dù điểm trung bình câu tốt. Trong kiểm chứng, từ quá yếu hoặc các lượt xung đột sẽ dẫn tới nghe lại. Ngưỡng là quy tắc kỹ thuật chưa hiệu chỉnh trên tiếng Việt hoặc tiếng Trung.
- Đối chứng ưu tiên không còn dừng ngay khi lần đầu khớp nhưng câu có dấu hiệu rủi ro. Giữ nguyên giới hạn hai lượt cho mỗi câu. Đổi phiên bản bộ nhớ bằng chứng, giữ checkpoint giải mã hợp lệ. Xóa số đếm cũ khi chạy lại, không cộng dồn kết quả vào lần sau.
- Đóng hộp thoại khi có đề xuất không ghi đề xuất thành đã duyệt. Kết quả thiếu dòng chỉ lưu các đối chiếu khớp, không áp dụng thay đổi hoặc tự chuyển bước. Với tác vụ đời cũ thiếu thông tin từng vùng, đề xuất có đầu hoặc cuối ngoài vùng đã giao không thể xác nhận cả lô.
- Hàng đợi kiểm tra trạng thái công bố trước khi báo hoàn tất. Tác vụ chưa có kết quả cấu trúc sẽ hiện cần duyệt thay vì 100%. Một số tác vụ cũ có thể cần kiểm tra thủ công dù đã tạo file. Chưa có giao dịch nguyên tử chung cho SQLite, Qt và file khi mất điện.

## Kết quả và giới hạn

Báo cáo hiện hành ở reports/rc1086_review. Các báo cáo thư mục khác là lịch sử. Phiên bản mới giữ các mục R01–R15 ở docs/RC1086_MULTI_EVIDENCE_VI.md. Cập nhật dưới đây thay thế thông tin cũ về việc chưa có model, Qt và uv.lock.

- Kiểm tra nguồn bằng Python 3.11.18 trên Linux, 540 lượt unittest đạt trong 26 nhóm, phân tích cú pháp 1.989 file. Các nhóm có thể trùng với pytest. Báo cáo gate/acceptance.json chỉ đo phạm vi tĩnh, hồi quy và decoder kịch bản.
- Qt offscreen đã mở cửa sổ chính, cửa sổ duyệt, đổi bộ lọc, thử chọn toàn bộ và loại dòng chỉ nghe ở 100%, 125%, 150%, 200%. Chưa kiểm tra màn hình thật hoặc xác nhận phát âm thanh qua loa. Thử nghiệm dùng scripts/smoke_rc1086_review.py.
- Cập nhật kiểm thử cũ RC595 để giả lập nguồn video đang mở và thêm ca nguồn sai. RC820 và RC822 kiểm tra trực tiếp trạng thái khi kết quả thiếu hoặc từ chối duyệt. Hàm chuyển bước chỉ tồn tại sau khi duyệt thành công. Mô phỏng RC822 cung cấp ngôn ngữ và phạm vi bản đồ lời nói như giao diện thực.
- Thử nghiệm ASR CPU int8 dùng Faster-Whisper 1.2.1, WAV tiếng Anh 12 giây, ba câu, 12 từ, tests/media/rc52. Các phép đo trong cpu/ dùng trọng số thật cục bộ. Tệp compare_*.json so sánh RC1085 với mã RC1086 trên cùng cấu hình. Thời gian có thể chịu ảnh hưởng tác vụ khác cùng chạy. Không dùng số này dự báo tốc độ trên máy đích.
- Kiểm chứng câu dùng cùng SRT đầu vào, so RC1086 Recheck (next) và bản này (final). Mỗi cấu hình chạy một lượt, không dùng cache. Với Small, số câu đúng được đối chiếu khớp tăng từ 0 lên 2, số câu cần nghe giảm từ 3 còn 1. Với Tiny, khớp 1 và cần nghe 2. Cả hai giữ lại câu sai thứ hai để nghe. Không tự sửa “up” hoặc “back” thành “now”. Sáu lượt giải mã mỗi bài. Cả hai lượt dùng chung một model nên vẫn có thể sai giống nhau.
- Bài thử bỏ từ có kiểm soát dùng timecode chuẩn và chủ động bỏ “tomorrow” ở câu 3. Small đưa ra một đề xuất bổ sung đúng. Nếu chấp nhận đề xuất duy nhất, WER mô phỏng giảm từ 1/12 xuống 0/12. Đây là bài thử khôi phục trên SRT tạo lỗi, khác với tỷ lệ lỗi nhận dạng ban đầu. Không ghi thay đổi vào dự án.
- Lượt thử Medium ban đầu bị ngắt, thiếu kết quả hợp lệ. Tác vụ đánh giá tự động đã chặn lần truy vấn tiến trình do rủi ro telemetry. Đã chạy lại các phép đo được dùng trong báo cáo với mạng bị vô hiệu hóa cho tiến trình đánh giá. Không có số liệu Medium.
- uv.lock được tạo từ pyproject.toml với đích Windows AMD64 và kiểm tra bằng uv lock --check --python 3.11. Chưa kiểm thử cài đặt sạch trên Windows, ASR tiếng Việt/Trung, âm thanh nhiều người, TTS, Sherpa, test toàn bộ lịch sử hay chạy portable offline. Chưa đạt bộ ngữ liệu sàng lọc 30 clip/120 phút. Chưa mở RC1087.

## Tái lập kiểm chứng trên dự án khác

Dùng SRT nguyên ngữ trước khi sửa. Bản tham chiếu chỉ được đọc sau giải mã. Thay tên file và mã ngôn ngữ cho đúng nguồn. Lệnh tạo báo cáo mới và không ghi đè SRT.

```powershell
.\.venv\Scripts\python.exe scripts\benchmark_cue_review.py video.mp4 truoc.srt chuan.srt ketqua.json --language vi --model small
```

Báo cáo matrix chỉ xét cặp câu có giao thời gian một-một, giao ít nhất nửa độ dài của cả hai. before và accept_all_simulation tính trên toàn bản. Đánh giá này không đo được toàn bộ luồng chỉnh timecode hoặc thêm câu ở khoảng trống. Dùng VERIFY_RC1086_FULL.bat cho nghiệm thu đích sau khi cài đủ phụ thuộc.

## Phương án nghe lại từ lượt nhận dạng trước

Trong cùng phiên, nếu lượt thử lại cho ra chữ khác, rê chuột lên dòng có cảnh báo ở bảng phụ đề để xem. Khi kiểm chứng thủ công trả về dòng cần nghe, cột đề xuất có thể hiện phương án này. Ví dụ thử nghiệm Small cho “We need to move up.”, lượt thử khác cho “We need to move now.” đúng với tham chiếu. Đây chỉ là gợi ý. Nghe đoạn gốc, rồi sửa trực tiếp ô nội dung nếu phù hợp.

Giới hạn 512 mục đầu của danh sách nghi vấn. Chỉ nhận phương án khác chữ có cùng nguyên văn nguồn sau chuẩn hóa, giao duy nhất một câu, chồng ít nhất 75% độ dài cả hai khoảng. Không dùng nếu có nhiều phương án khác nhau cho cùng một câu. Gợi ý trong cửa sổ nghe được ràng buộc với nhận diện tệp, biên, nội dung, ngữ cảnh, vai và karaoke. Không tự chọn, không được đưa vào nhóm áp dụng hàng loạt. Khi mở lại dự án cần nhận dạng lại để có gợi ý của phiên mới. Không có model thứ hai độc lập.

Kiểm tra tái hiện giao diện dùng dữ liệu thật đã xuất từ benchmark Small. Chạy reports/rc1086_review/replay_gui.py từ thư mục VNVoice với PYTHONPATH=src, QT_QPA_PLATFORM=offscreen và VNVOICE_DATA_DIR trỏ tới thư mục tạm riêng. Kịch bản thay hàm tự lưu, tự xuất và lời mời hoàn thiện bằng hàm rỗng để không ghi dự án. Kết quả ở gui_replay.log.
