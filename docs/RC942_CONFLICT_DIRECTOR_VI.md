# RC942 – Intelligent Conflict Review Director

Thay thứ tự thời gian bằng ưu tiên ngữ cảnh khả thi theo ngân sách, số nội dung thay thế khác nhau (giảm dần), chi phí ngữ cảnh (tăng dần), rồi timecode. Không coi số giả thuyết là xác suất đúng. Không tăng ngân sách, tối đa một decode mới, tám cache hit như RC941. Kết quả xác minh báo cả timecode khớp và hướng duyệt: câu đang giữ có hỗ trợ, câu thay thế cùng mốc, câu thay thế lệch mốc, hoặc nghe đối chiếu. Không sửa Cue tự động vì cùng model không phải chứng cứ độc lập. Không thay đổi khóa checkpoint.

Kiểm thử: 11 bài trực tiếp RC940–942 đạt; 433 bài hồi quy chọn lọc RC870–942 và RC99 đạt (21.62s). Dữ liệu tổng hợp, ASR giả lập; chưa benchmark model thật, WER/CER, DPI, suite đầy đủ. Chưa tự giải quyết nội dung hay xử lý lời nói chồng nhau. Ưu tiên nhiều giả thuyết là heuristic chưa hiệu chỉnh.

Lệnh: `PYTHONPATH=src pytest -q tests/test_rc8[789][0-9]*.py tests/test_rc9[01234][0-9]*.py tests/test_rc99_smart_workspace.py`.
