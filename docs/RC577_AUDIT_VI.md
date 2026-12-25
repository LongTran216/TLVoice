# RC577 – Unified Workspace Optimization (candidate)

Phạm vi thực tế: sửa phụ thuộc thuyết minh không được chọn trong xuất video. Không thay đổi thuật toán ASR, phân vai, TTS hay thiết kế tổng thể workspace.

- GUI lấy chế độ âm thanh một lần, chỉ đọc đường dẫn thuyết minh khi chế độ sử dụng nó. Không kiểm tra hay lưu chữ ký nguồn thuyết minh nếu chọn giữ âm thanh gốc. Giữ nguyên giá trị trường nhập để có thể chuyển chế độ.
- API render_video bỏ qua narration trong chế độ original trước kiểm tra đường dẫn, chữ ký, lệnh FFmpeg. Các chế độ mix/replace vẫn kiểm tra đầu vào như trước. Xuất không có phụ đề hoặc thuyết minh đang dùng vẫn bị từ chối theo chính sách hiện có; không biến thành công cụ remux thuần túy.
- Kiểm tra fingerprint lồng tiếng một lần, cảnh báo track cũ được giữ nguyên. Không bỏ kiểm tra tính toàn vẹn nguồn thực sự dùng.
- Kiểm thử chọn lọc: 47 passed. Kiểm thử mở rộng theo tên tệp video/media/mix/production/RC570–577: 268 passed in 31.60s (bao gồm nhóm có giao nhau; không cộng dồn). Công cụ gọi lệnh hết thời gian chờ nhưng log pytest đã có tổng kết.
- Kiểm thử FFmpeg thật: video tổng hợp 1 giây có âm thanh AAC, phụ đề ASS, đường dẫn thuyết minh không tồn tại. Xuất thành công với original, SHA-256 luồng âm thanh copy trước/sau giống nhau. Không đo tốc độ toàn tác vụ.
- Chưa chạy toàn bộ hồi quy; thiếu PySide6/model để nghiệm thu GUI, DPI, AI, RAM Windows. Chưa hoàn thiện toàn bộ hợp nhất workspace, phân vai, nhận dạng. Không bổ sung phụ thuộc hay model.
