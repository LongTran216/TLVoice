# Đánh giá chất lượng trên dữ liệu có nhãn
Tạo file `paired.json` UTF-8 chứa danh sách cặp đã đối chiếu thủ công, ví dụ:
```json
[{"reference":{"start_ms":1000,"end_ms":2000,"text":"Xin chào","speaker":"Nam 01"},"prediction":{"start_ms":900,"end_ms":2100,"text":"Xin chào","speaker":"Nam 01"}}]
```
Chạy `uv run --no-sync python -m vnvoice.acceptance_metrics paired.json`.
CER được tính sau chuẩn hóa và bỏ khoảng trắng/dấu câu; không phải WER hoặc DER. Các vai phải dùng cùng ánh xạ nhãn. Các câu bỏ sót/thừa không được tính; phải đánh giá riêng. Không dùng kết quả mẫu làm chứng nhận model.
