# RC1086 — Evidence Convergence (checkpoint mã nguồn, chưa phát hành)

Ngày 17/12/2026. Nền: RC1086 Acoustic Rescue Source Checkpoint.
Không đổi số phiên bản, không phát hành RC1087. Bản này chưa nghiệm thu toàn bộ R01–R15.

## Thay đổi thực thi

- Lượt cứu âm học v3 chọn view có VAD hỗ trợ trước, ưu tiên lời thoại nhỏ và vùng hoàn toàn chưa có đề xuất. Nếu lượt đầu không tạo ứng viên và view khác không có VAD dương, hoặc chỉ là phần đuôi vùng đã phủ một phần, hoãn lượt dư. Không chuyển vùng hoãn thành im lặng hay đã xác nhận. Khi cả hai view hỗ trợ và vùng chưa có ứng viên, giữ đường chuyển chiến lược; vẫn yêu cầu đồng thuận và PCM nguồn.
- Khi chạy Deep toàn bộ lựa chọn và không kích hoạt ASR độc lập, căn lại riêng đề xuất mới bằng biên PCM số 0 tuyệt đối. Đọc tối đa 25 giây/cue; chỉ cắt từ 100 ms đệm mỗi biên, giữ tất cả sample khác 0 khi làm tròn mốc ms, giữ ít nhất 100 ms và toàn bộ metadata. Không cắt theo ngưỡng năng lượng, không sửa cue hiện có, không thay đổi text; bỏ qua đề xuất liên kết hash chiến lược đã kiểm chứng hoặc khoảng xung đột nội dung. Cập nhật khóa phân luồng duyệt và hình học còn thiếu sau cắt.
- Kiểm tra fingerprint narration ngay sau render mixer, trước ffprobe, và giữ kiểm tra cuối trước xuất. Tránh báo kết quả bất định nếu đầu vào đã thay đổi.
- Giữ UI đã có: Chỉ chọn vùng nghi thiếu, Deep cho toàn bộ lựa chọn, không có mục Chỉ quét dùng độc lập, header trạng thái không mất khi thu nhỏ. Kiểm tra lại trên Qt thực.
- Không bổ sung model hoặc dịch vụ mới. Các sửa lỗi mã nguồn chính nằm trong acoustic_rescue.py, selected_gap_recovery.py, selected_timing.py, video_recovery_controller.py và video_mixer.py.

## Benchmark với Whisper Tiny thật, CPU 4 luồng

53 giây fixture tiếng Anh có 12 vùng lời thoại tham chiếu (cùng 3 câu, 4 chế độ), 3 vùng âm nền không lời. Dữ liệu kiểm soát tạo bằng make_rc1086_noise_fixture.py, không phải phim thực. Cùng manifest, model hash, threads, lựa chọn Deep, không dùng ASR độc lập; model địa phương, HF offline. Mỗi phép đo là một lượt, gồm nạp model/xử lý từng case; thời gian có biến thiên. Báo cáo máy đọc: reports/rc1086_convergence/baseline.json và final_model.json. Không dùng kết quả test mock để tuyên bố CER/WER.

| Chỉ số | Nền Acoustic Rescue | Checkpoint này |
|---|---:|---:|
| Số lượt ASR | 38 | 34 |
| Tổng giây audio đưa vào ASR | 141,94 | 134,60 |
| Tổng thời gian các case | 16,546 s | 15,042 s |
| CER gộp | 79/168 = 47,02% | 79/168 = 47,02% |
| WER gộp | 24/48 = 50% | 24/48 = 50% |
| Vùng dương có đề xuất | 7/12 | 7/12 |
| Vùng dương đúng text hoàn toàn | 4/12 | 4/12 |
| Âm nền có đề xuất sai | 0/3 | 0/3 |
| Clean: MAE đầu/cuối (2 câu đúng text) | 360/314 ms | 0/94 ms |
| Quiet: MAE đầu/cuối (1 câu đúng text) | 380/168 ms | 0/168 ms |
| Tone noise: MAE đầu/cuối (1 câu đúng text) | 240/188 ms | 240/188 ms |

Giảm 10,5% lượt ASR, 9,1% thời gian quan sát; không phải cam kết tốc độ máy người dùng.
4 đề xuất giảm tổng 1749 ms phần đệm số 0. Không cải thiện CER/WER hoặc số lời thoại phục hồi; noise không có exact-zero không được cắt. Không có đủ bằng chứng về độ chính xác của các câu sai text. Giảm decode có thể bỏ lỡ một ứng viên ở bộ dữ liệu khác, nên vùng hoãn phải luôn hiển thị là pending.

Đã thử tăng gain ở lần packed đầu và bỏ vì CER tăng từ 79 lên 80 lỗi; cũng thử crop padding trước inference, bỏ vì chất lượng nhận dạng kém đi. Các log firstpass/adaptive/crop_probe là thử nghiệm bị loại. Không trộn số đo thử nghiệm với số đo final_model.

## Kiểm thử và hồi quy

- Scoped regression 2133 pass, 33 subtests pass, 1 fail do môi trường thiếu pytesseract. Sau cài pytesseract, chạy lại đúng node fail: 1 pass. Không tuyên bố toàn suite đã chạy lại sau cài hoặc sau bổ sung test bảo vệ receipt.
- Nhóm timing/selection/benchmark cuối: 24 pass (evidence_timing_tests.log).
- Rà lại toàn bộ 15 file có 17 node fail lịch sử: 72 pass, 9 fail (regression_final.log). Giải quyết 8/17 node fail cũ: 1 sửa thực thi mixer, 7 sửa hợp đồng test lỗi thời (giữ lời thoại partial, dùng lịch chung, cache epoch, stop proof, kiểm tra vai đã biết khi dịch, phục hồi graceful + cleanup). Không gọi 7 chỉnh test là lỗi ứng dụng đã sửa.
- Các fail còn lại nằm trong compact_graphite, RC105 layout, RC304 story + AI controls, RC306 2 memory case, RC551 GUI wiring, RC568 gate, RC67 legacy translation. Giữ nguyên assertion những ca này; một số có thể là hợp đồng lịch sử xung đột thiết kế hiện tại, nhưng chưa đủ bằng chứng đóng.
- Offscreen Qt ở DPI 100/125/150%, 4 kích thước 1480x840, 1050x700, 900x600, 760x540, 11 trạng thái header mỗi kích thước; chọn đúng 299/599 vùng isolated, Deep bật. Các log ui_*.log. Không phải Windows native, không đo render thực hoặc DPI đa monitor.
- Toàn suite hơn 9500 test chưa chạy trong vòng này. Môi trường Linux, không phải máy Windows 11 CPU 16 GB của người dùng.

## Nghiệm thu còn mở
R01–R02: đa bằng chứng hiện có; chưa hiệu chỉnh trên corpus thật đa ngôn ngữ.
R03–R06: evidence route, đổi chiến lược và pending an toàn; chưa cải thiện CER/WER trên fixture có nhiễu, chưa kiểm chứng lợi ích phục hồi lời rất ngắn đối với tiếng Trung/Việt.
R07–R08: giảm decode trên fixture; chưa đo peak RAM/RTF dài và reuse trên Windows.
R09–R11: checkpoint/hàng đợi và test scoped; còn hồi quy, chưa fault injection Windows.
R12–R13: UI offscreen pass; chưa nghiệm thu người dùng/native Windows.
R14: benchmark Tiny thật fixture tiếng Anh đã chạy; phim dài Trung/Việt chưa có video và SRT thoại nguyên ngữ đáng tin cậy, chưa đo model medium/large trên máy đích.
R15: ZIP nguồn đầy đủ, chưa chứa runtime/model/offline portable và chưa có nghiệm thu phát hành.

## Lặp lại benchmark
Xem docs/RC1086_ACOUSTIC_RESCUE_VI.md và scripts/make_rc1086_video_corpus.py. Dùng cùng audio, SRT chuẩn, model địa phương, 4 luồng, cùng baseline và candidate. Đối với phim tiếng Việt, WER của runner là token tách theo khoảng trắng; báo riêng CER và timecode các cue chính xác. Đo ít nhất 3 lượt cùng cấu hình. Không dùng SRT ASR tự tạo làm ground truth.

