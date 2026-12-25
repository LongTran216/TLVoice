# RC72 validation

Linux: 34 passed, 1 skipped nhóm identity/refinement/classifier/RC71/review; nhóm bổ sung 23 passed (có 5 bài trùng). Kiểm tra cú pháp và ZIP. Không có inference model thật, Windows/PySide6, DER/JER hay benchmark RAM.

Chưa hoàn thành: tự cài CAM++, hiệu chuẩn ngưỡng theo model, tự tách cụm bị gộp sai, hồ sơ xuyên tập, phân vai theo từ, retry theo hồ sơ, GUI review chi tiết nguồn nhãn kế thừa, đo CER/DER/JER. Batch cần model phân loại giọng khi dùng Nam/Nữ hoặc Kết hợp; khóa batch mới có thể chạy lại các bước. Không thay đổi logic ASR RC71.
