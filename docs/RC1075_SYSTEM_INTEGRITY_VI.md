# RC1075 – System Integrity & Recovery (ứng viên mã nguồn)

Nền nguyên vẹn RC1074. Phiên bản 18.0.257rc1075; không bổ sung trọng số model, không đổi cấu hình mặc định hoặc chính sách xác nhận vai. Đây không phải Portable Offline, không phải Final.

## 1. Hợp nhất kết quả Truyện dài

- Engine Narrative v2 và scene legacy cùng xuất outcome schema `vnvoice.story-outcome.v1`. Offline-only cũng trả kết quả theo hợp đồng này. Không biến kết quả lỗi/partial thành worker success 100%.
- Phạm vi là tập ID hợp lệ chưa xác nhận và nằm trong lựa chọn. `outside_scope_targets` khác `oversize_targets`. `completed_target_ids` và `remaining_target_ids` phân hoạch phạm vi; không nhập nhằng câu ngoài phạm vi là câu quá dài.
- `completed_targets` đếm câu đã đối chiếu hoặc kiểm tra bằng chứng, không phải độ chính xác. `needs_review_targets` đếm câu đã xử lý nhưng chưa được xác nhận; `unresolved_targets` là tổng câu chưa rõ tên trong phạm vi, kể cả chưa phân tích.
- Câu quá dài vẫn giữ nguyên văn bản, liệt kê ID và báo chưa hoàn thành; không tự cắt thoại để ép context hoặc suy đoán vai thiếu bằng chứng. Người dùng có thể thử context 8K hoặc duyệt thủ công.
- Hoàn thành = không còn mục chưa phân tích hoặc cần duyệt trong phạm vi. Cần duyệt = đã xử lý phạm vi nhưng chưa xác nhận. Chưa hoàn thành = vẫn còn đích không xử lý được. Tạm dừng = ngân sách/dịch vụ/thiếu RAM, chạy lại từ checkpoint nếu hợp lệ. Lỗi = lỗi vĩnh viễn/runtime/định dạng. Đã dừng = hủy.
- Thanh tiến trình GUI và nhật ký audit nhận đúng outcome. Audit lưu số liệu, không lưu văn bản/khóa API và không thay thế checkpoint engine. Công việc GUI audit không phải tác vụ replayable. Không đổi hợp đồng kết quả của các engine ngoài Truyện dài.

## 2. Phục hồi và an toàn

- Lazy probe chỉ khi cần inference; đáp án cache vẫn dùng khi budget = 0. Cả Balanced/Deep và legacy tiếp tục duyệt cache sau hết budget hoặc lỗi mạng có thể phục hồi, không gọi lặp dịch vụ lỗi trong cùng phiên.
- HTTP 408/429/500/502/503/504, URLError, timeout, connection failure, thiếu RAM có kiểu lỗi riêng: trì hoãn. HTTP 400, lỗi cấu hình/thiếu file, lỗi runtime khác: dừng với báo lỗi, không tự thử lại. Hủy tại ranh giới yêu cầu, giữ kết quả đã hoàn tất và checkpoint nếu có. Đối với dịch vụ ngoài không sở hữu tiến trình, request đang chạy vẫn chịu timeout hiện hành (không giết tiến trình ngoại lai).
- Không nới lỏng cổng kiểm tra nguồn hoặc danh tính model. Lỗi đổi model hoặc dịch vụ ngoài xuất hiện khi đang dùng checkpoint xác minh phải abort, không công bố kết quả trộn danh tính. Cache policy/prompt không đổi.
- Không tuyên bố phần offline hoàn tất AI; giữ văn bản gốc và trạng thái chưa chắc chắn. Không có retry tự động vô giới hạn hoặc cơ chế tự tải model mới.

## 3. Bản đồ kiến trúc và kế hoạch RC1076

`reports/rc1075/architecture.json`: bản đồ import nội bộ, external imports, chu trình phụ thuộc, toàn bộ phương thức MainWindow và reachable set từ các entrypoint. Đây là phân tích AST, không phải call graph runtime; import muộn/dynamic có thể không được ghi nhận. Không xóa module dựa vào reachability tĩnh.

Đường chính hiện tại:
- MainWindow._director_smart -> _director_analyze (offline) / _director_understand (AI) -> analyze_offline_project / analyze_project -> character_director.analyze_story_project -> local_ai_runtime.managed_review -> story_narrative_v2.review -> Checkpoint + source evidence + request_scene.
- Hai đường đối chứng legacy _director_managed_review / _director_semantic_review -> managed_review / scene_review. Cùng checkpoint policy, transport latch, outcome nhưng khác engine attribution; giữ riêng validator, không trộn kết quả.
- MainWindow.enqueue -> TaskWorker.run -> gui_task_scope -> JobStore, execution_report và resource admission -> callback _task_done. Outcome chuẩn hóa ở task_outcome.py.
- Video recognition: main -> subtitle_ai / coverage_asr / pipeline_recovery -> completion_pipeline / evidence, giữ nguyên. Speaker: speaker_worker / sherpa_speaker -> speaker_* evidence/identity -> review UI. Dubbing: subtitle_dubbing / dubbing_worker, TTS, mix/FFmpeg. Composer: long_video_workspace -> long_video_composer. Các đường này cần kiểm tra runtime trước khi hợp nhất.

Điểm trùng lặp cần thiết kế lại: probe/phase cache và bộ đếm giữa story_scene_ai và narrative_v2; kiểm soát tiến trình ở main/worker/job store; phân loại dữ liệu risk và evidence ở completion/recovery; bộ dữ liệu preview/timeline/table; resource admission và model lease vốn đã có, không tạo governor mới. RC1075 đã tách shared outcome và transport classification; không đổi validator, scoring, cache policy.

Kế hoạch tách MainWindow không làm một lần:
1. Tách facade trạng thái tác vụ và command route; test snapshot/nút, signal, lifecycle.
2. Tách StoryWorkspace/controller, giữ widget accessor tương thích; test đọc/duyệt/lưu/xuất.
3. Tách VideoRecognitionController và SpeakerController; adapter table/timeline giữ nguồn chính thống, manual lock, undo.
4. Tách PreviewController/AudioMixer/ComposerWorkspace và RuntimeSettings; benchmark Qt/DPI và RAM.
5. Chỉ xóa adapter cũ sau runtime coverage, hồi quy và parity.
Không thay giao diện, tách 13.000 dòng MainWindow hoặc thêm model ở RC1075; đây là kế hoạch cho RC1076.

## 4. Nghiệm thu

`VERIFY_RC1075.bat` chạy cổng nguồn có kiểm tra nguồn không đổi, cú pháp AST, các nhóm unittest thực, mã phiên bản và bản đồ kiến trúc. Có thể thêm `--baseline "D:\RC1074\VNVoice"` để bắt buộc benchmark A/B (không có baseline thì báo not_run). `BENCHMARK_RC1075.bat --baseline "D:\RC1074\VNVoice"` chạy replay riêng.
`VERIFY_RC1075_FULL.bat --models --speech "D:\test\speech.wav"` gọi cổng production hiện có, chạy full pytest theo shard và smoke real models; dữ liệu thực phải thuộc quyền sử dụng của người dùng. Model smoke không phải benchmark chất lượng. Dùng `VERIFY_DPI.bat`, `VERIFY_PORTABLE_RUNTIME.bat` và benchmark media thực riêng trước Final. Không ghi PASS cho nhóm không chạy; các kết quả lịch sử trong reports không phải chứng nhận RC1075.
