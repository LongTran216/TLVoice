# RC288 – RC282 Dubbing Restoration

Khôi phục riêng tác vụ Lồng tiếng theo yêu cầu, lấy RC287 làm nền. So sánh hai ZIP thực tế RC282 và RC287. `subtitle_dubbing.py`, `autonomous.py`, `production_emotion.py` giống từng byte RC282. `main.py` giống RC282 ngoại trừ ba cụm thay đổi typography (khoảng cách cột, hàng, xem mẫu). Giữ nguyên `production_caption.py` RC287.

- Khôi phục 5 chế độ RC282 (adaptive mặc định, safe, custom, off, strict), kiểm tra thời lượng TTS, tạo lại câu và đối chứng Whisper cũ.
- Loại bỏ natural/sequential, kiểm tra nhanh, rút gọn Gemini/JSON, hiệu chuẩn thời lượng và ba module mới liên quan. Không thay đổi dịch thuật Gemini thông thường.
- Cấu hình sản xuất RC283–287 dùng natural/sequential không tương thích; RC282 validation từ chối thay vì tự chuyển chế độ. Tạo lại tác vụ với lựa chọn RC282. Chế độ off có thể chồng lời, strict/adaptive có thể tăng tốc mạnh, đúng hành vi cũ.
- Giữ chữ dọc tiếng Việt, khoảng cách âm, cache hình học, thư viện mẫu. Giữ sửa kiểm thử cũ liên quan giao diện phụ đề. Loại bỏ bài kiểm thử chức năng dubbing đã gỡ, tách và giữ các bài typography RC283/286. Thêm kiểm thử chống hồi quy RC288.

Kiểm thử chọn lọc: 115 passed, 1 skipped (Qt); startup scope 0 unresolved globals; compileall đạt. Chưa chạy full suite, chưa nghiệm thu Windows/AI thật. Không thêm dependency.
