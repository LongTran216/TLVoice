# RC1086 — Unified Workflow Publication
**18.0.268rc1086 — ứng viên tích hợp, không phải bản release đã chứng nhận.**

## Mục tiêu
Bảo toàn FIFO/JobStore của Unified Task Lifecycle, bổ sung hợp đồng outcome có schema, số lượng đã xử lý/cần duyệt và trạng thái công bố:
- pending: engine đã trả báo cáo, chờ GUI.
- applied: kết quả đã áp dụng.
- not_applied: kết quả bị từ chối, ví dụ nguồn hoặc phụ đề đã đổi.
- partial: nội dung đã cập nhật nhưng xuất file hoặc lưu phiên chưa thành công.
- reported: đã trình bày báo cáo; không đồng nghĩa với chất lượng đã được người dùng xác nhận.

Receipt chỉ mang enum và số lượng, không chứa văn bản nguồn, đường dẫn, API key. Khi có engine receipt, JobStore khóa loại, phạm vi, số đã hoàn tất và trạng thái tại điểm giao; không nhận bản công bố có dữ liệu không khớp. Trạng thái 100% chỉ dành cho completed. Tác vụ bị từ chối xuất hiện 0% công bố, không có nghĩa inference không chạy. Còn việc cần duyệt/lưu/xử lý thì tối đa 99%; số liệu chi tiết được giữ trong receipt.

## Điểm tích hợp
| Tác vụ | Chính sách mới |
|---|---|
| Dịch HY-MT / Qwen / Gemini | Khóa nguồn, IDs và snapshot; không báo hoàn thành nếu kết quả cũ, thiếu hoặc sai cấu trúc. Kiểm tra xuất SRT tự động và lưu phiên; lỗi sau áp dụng được ghi partial. Dịch đã áp dụng nhưng chưa kiểm chứng ngữ nghĩa được ghi needs_review. |
| Lồng tiếng | Cấu hình hoặc nguồn đổi thì không gắn track cũ, ghi not_applied. Kiểm tra file tồn tại và metadata, đánh dấu cần duyệt nếu có cảnh báo tốc độ, trùng clip, dịch mốc hoặc không đọc metadata. Cache và file đã tạo được giữ lại. |
| Kiểm tra TTS | Yêu cầu đủ phạm vi hàng báo cáo; phân loại cảnh báo đo thời lượng/nội dung thay vì báo hoàn thành mọi trường hợp. |
| Studio Hội thoại/Phụ đề | Giữ kết quả WAV/MP3/SRT; trường hợp có hàng cần nghe hoặc PCM trùng khác lời được ghi needs_review. |
| Xuất video GUI | File mất/0 byte = failed; thiếu bằng chứng metadata = needs_review; hoàn thành chỉ biểu thị tác vụ, không chứng nhận hình ảnh hoặc đồng bộ. |
| TTS đơn/lâu | Lỗi hoặc metadata không đọc được chuyển needs_review khi worker trả file; bộ kiểm tra chỉ đọc header. |
| Batch GUI | Hiển thị số đã xuất, lỗi, chờ, tạm dừng, cần duyệt/thiếu evidence. Giữ API run_batch/run_batch_gui cũ; GUI dùng run_batch_report mới. Đối chiếu output/input/config lần cuối trong lock để phát hiện job sau ghi đè kết quả job trước. Không tự chạy lại. |
| ASR | Bảo toàn outcome hiện có, ghi rõ not_applied thay vì chỉ callback_returned khi publication bị từ chối. |
| RAM thấp | TTSMemoryPause là paused thay vì cancelled; không tự replay ticket, dùng checkpoint engine nếu hợp lệ. |

## Kiểm thử
- 24 nhóm unittest nguồn, 512 lượt chạy đạt (có lặp module), 1.983 tệp cú pháp không lỗi.
- 15 kiểm thử bổ sung: GUI methods bằng AST + widget giả, SQLite/receipt binding, RAM pause, batch manifest, trường hợp file bị ghi đè, fallback không báo hoàn thành.
- A/B đúng nguồn Unified Task Lifecycle: 5 kịch bản callback giả lập báo 100% sai ở baseline; candidate 0/5 báo completed sai. Đối chứng không chạy Qt/model.
- Target gate cùng SHA: incomplete, chưa có Windows/Python3.11/PySide6/pytest/model/uv.lock. Không cấp chứng nhận.
- Xem reports/rc1086_workflow_publication_candidate.

## Hướng dẫn xác nhận trên Windows
1. Giải nén thư mục riêng, giữ backup dữ liệu. Dùng hồ sơ thử riêng.
2. INSTALL.bat (lock đúng theo tài liệu RC1086 Closure), VERIFY_RC1086.bat (nhóm workflow_publication).
3. Dịch 3 cue; trong lúc chạy thử chỉnh phụ đề/đổi video, xác nhận không ghi đè và trạng thái not_applied. Thử thư mục xuất không ghi được, xác nhận văn bản đã áp dụng và trạng thái partial.
4. Lồng tiếng với clip thử: đổi cấu hình giọng khi chờ; kiểm tra không gắn track cũ, track đã lưu vẫn còn. Thử báo cáo cần sửa thời lượng.
5. Batch hai nguồn; nguồn thứ hai mất, xác nhận báo cáo tổng hợp đúng và mở Chi tiết batch. Kiểm tra vị trí file đầu ra khác nhau trong workflow thật.
6. Kiểm thử TTS thiếu RAM trong môi trường thử có giám sát; xác nhận paused và dùng checkpoint có sẵn. Không gây áp lực RAM tùy tiện trên máy làm việc chính.
7. Full regression, Windows DPI, corpus model thật, đóng gói clean Portable Offline theo tài liệu Closure.

## Giới hạn
- Không có transaction chung giữa bảng Qt, casting và file SRT; receipt mô tả partial, không tự rollback mọi thay đổi sau lỗi. Người dùng phải lưu/kiểm tra trước khi chạy lại.
- Các callback chưa được chuyển đổi vẫn chạy theo hợp đồng trước. Không tuyên bố mọi module GUI có publication receipt.
- Không thay đổi mô hình/thuật toán ASR, diarization, TTS, dịch hoặc FFmpeg. Không khẳng định cải thiện tốc độ hay CER/WER. Kiểm tra metadata khác với xác nhận chất lượng thật.
- Số RC giữ nguyên vì các cổng phát hành còn thiếu; build ZIP này là mã nguồn.
