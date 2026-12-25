# RC1076 — Unified Architecture & Story Workspace (ứng viên mã nguồn)

Nâng từ RC1075, phiên bản 18.0.258rc1076. Không yêu cầu tải thêm model. Không thay chính sách xác định vai, prompt, schema checkpoint, hay cấu hình hiệu năng mặc định.

## 1. Thành phần chính thức

- `main.py`: điều phối cửa sổ, layout Truyện dài, menu thông minh và hàng đợi tác vụ chung. Không tạo hàng đợi mới.
- `story_workspace_controller.py`: controller/mixin cho nhập văn bản và vai, phân tích ngoại tuyến, AI, phục hồi, duyệt, sửa/lưu/export/render. 28 phương thức cũ chuyển khỏi MainWindow; bổ sung điểm tiếp nhận, công bố và kiểm tra nguồn. Layout giữ nguyên.
- `story_workspace_state.py`: ticket theo revision và context; từ chối callback cũ khi nguồn/chương/endpoint/model thay đổi; giữ khóa tới khi tác vụ trả về, kể cả kết quả lỗi. Kiểm tra phân hoạch span liên tục, đầy đủ, chính xác trước khi thay dữ liệu. Bộ đếm chưa biết/chưa định danh/gợi ý tách biệt, không đếm kép hay đếm vai đã duyệt.
- `story_narrative_v2.py` và `story_scene_ai.py`: tiếp tục giữ logic phân vai, quy tắc bằng chứng và validators riêng. Không trộn checkpoint giữa engines.
- `story_inference_session.py`: hợp nhất lookup/ghi cache raw, budget, lazy probe, hạch toán request, latch mất kết nối và phân loại lỗi. Cache hit không tiêu tốn budget, có thể dùng tiếp khi dịch vụ tạm mất. Lỗi cache không phá hủy kết quả đã xử lý. Outcome vẫn ở `task_outcome.py`.
- `story_narrative_prompt.py`: chuyển prompt nguyên văn khỏi engine; `story_local_client.py`: giao tiếp HTTP cục bộ độc lập với quản lý runtime. API tương thích được giữ ở đường nhập cũ.
- `studio_checkbox.py`: trích xuất checkbox hiện có; cấu hình sản xuất hàng loạt không còn import MainWindow.

Các đường xử lý media ASR/TTS, phục hồi phụ đề, timeline, preview và quản lý model giữ nguyên; không xóa module dựa vào import graph tĩnh.

## 2. Luồng xử lý

GUI → StoryWorkspaceMixin → hàng đợi chung → engine offline/AI → engine-specific evidence validation ← shared transport + checkpoint → outcome → ticket/context + exact source validation → cập nhật workspace, trạng thái và hiển thị duyệt. Callback cũ không được áp dụng vào văn bản/chương mới. Không tự xác nhận kết quả AI hay bỏ câu quá dài.

## 3. So sánh tĩnh và kiểm thử

| Chỉ số | RC1075 | RC1076 |
|---|---:|---:|
| Phương thức khai báo tại MainWindow | 438 | 410 |
| Dòng main.py | 14589 | 14066 |
| Import nội bộ trực tiếp của main | 210 | 203 |
| Nhóm phụ thuộc vòng tĩnh | 8 | 7 |
| Module Python vnvoice | 484 | 490 |
| Cạnh import nội bộ tĩnh | 1834 | 1847 |

Số module/cạnh tăng vì phân ranh giới trách nhiệm, không phải giảm toàn bộ độ phức tạp. Graph AST không chứng minh đầy đủ runtime. Còn 7 nhóm vòng; không phải kiến trúc đã tách hoàn toàn.

Replay RC1075/RC1076: 15/15 tiêu chí (5 kịch bản cho mỗi engine: sạch, lỗi transport, sai định dạng, hết budget, hủy; đọc checkpoint chéo cho mỗi engine; ba điều kiện kiến trúc/prompt). So sánh chính xác rows, stats, calls, policy và hash prompt. RC1075 checkpoint: Narrative 4 cache hits/0 request mới, legacy 2 cache hits/0 request mới, cùng kết quả. Provider giả lập quyết định; không đo tốc độ inference thực tế, RAM hoặc độ chính xác AI.

19 test RC1076 mới kiểm tra state, controller qua AST và đối tượng giả lập, transport/cache và import routes. Một số bài kiểm tra lịch sử được điều chỉnh đường tìm phương thức, lớp cơ sở hoặc đường mock sau khi chuyển file; không nới tiêu chí hành vi tương ứng.

## 4. Tái nghiệm thu

Giải nén RC1075 gốc ở thư mục khác. Trong RC1076, sau INSTALL.bat:

    VERIFY_RC1076.bat --baseline "D:\RC1075\VNVoice"
    BENCHMARK_RC1076.bat --baseline "D:\RC1075\VNVoice"
    VERIFY_RC1076_FULL.bat --models --speech "D:\test\speech.wav"

Cổng nguồn bắt buộc baseline đúng RC1075 để PASS. Thiếu baseline vẫn ghi kết quả test nhưng trả FAIL cho cổng tổng hợp. Báo cáo mới trong thư mục acceptance_rc1076_*; kết quả đóng gói ở reports/rc1076. Cổng full sản xuất, VERIFY_DPI.bat và VERIFY_PORTABLE_RUNTIME.bat cần chạy trên máy đích Windows 11 CPU-only 16GB. Benchmark thực tế phải có văn bản/nhãn phân vai/audio của người dùng, đo chất lượng và latency/RAM. Không đưa thông tin chứng nhận Windows, full regression, model hoặc portable nếu chưa chạy. Các báo cáo lịch sử trong ZIP không đại diện cho RC1076.

## 5. Bước kế tiếp

Tách controller nhận dạng và phục hồi phụ đề khỏi MainWindow, xác lập nguồn chuẩn cho manual lock, table/timeline, checkpoint và trạng thái coverage. Chỉ hợp nhất các đường trùng sau khi có replay bằng chứng và benchmark thực. Sau đó tách speaker, dubbing và preview/composer theo ranh giới tương tự, tránh tái cấu trúc đồng loạt không kiểm chứng.
