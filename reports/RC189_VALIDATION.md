# RC189 – Unified Runtime & Resource Intelligence

Phạm vi đã triển khai: chuyển lồng tiếng batch qua worker RC188; phân nhóm RAM vật lý khả dụng 8GB/16GB/higher; thu hồi TTS nhàn rỗi chủ động trên máy nhóm 8GB; mở rộng hiển thị RSS tiến trình con khi tác vụ hoạt động; ghi rõ CPU là ngân sách, không phải mức sử dụng. Giữ nguyên model, ngưỡng RAM và thuật toán kiểm chứng. Portable EXE vẫn dùng đường xử lý trực tiếp.

## Kiểm thử
Linux, PYTHONPATH=src, VNVOICE_DATA_DIR=/tmp/rc189-data.
`python -m pytest -q tests/test_rc17* tests/test_rc18* tests/test_rc109_production_mix.py`
113 passed in 21.21s. Nhóm chọn lọc trước đó 15 passed in 6.85s. Kiểm tra AST toàn bộ src. Batch mix sử dụng hàm TTS giả lập, không phải suy luận model thật.

## Tồn đọng
Chưa có điều phối model xuyên tiến trình toàn hệ thống, tự phục hồi RAM, tích hợp worker frozen, quota cache thống nhất, watchdog chung hay chính sách CPU riêng theo engine. Phân nhóm RAM không phải kiểm chứng khả năng chạy model. Chưa đo hiệu năng hoặc RAM đỉnh VieNeu thật, chưa nghiệm thu Windows, chưa chạy toàn bộ suite. Các tồn đọng RC188 và trước đó vẫn giữ nguyên nếu không được nêu đã xử lý ở đây. Tiếp theo RC190 Visual Restoration & Removal Completion, đồng thời duy trì backlog RC189.
