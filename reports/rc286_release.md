# RC286 – Compact Natural Dubbing & Typography

- Kế thừa RC285, tích hợp hiệu chuẩn thời lượng giọng trong phiên và Gemini đề xuất rút gọn có xác nhận, không tự sửa nội dung.
- Hai chế độ GUI: giữ tốc độ (mặc định, xếp nối tiếp không chồng giọng), cân nhẹ tối đa 1.30×. Chế độ cũ giữ ở backend để tương thích.
- Kiểm tra nhanh và Rút gọn lời thoại: cùng hàng, mỗi nút chiếm 3/6 cột, chiều cao 28–32, khóa trong lúc tạo giọng.
- Chữ dọc: khoảng cách hàng -70..100%, cột -50..100%, mặc định GUI -30% và 0%.
- Hồi quy toàn bộ trước chỉnh bố cục cuối: 2910 đạt, 7 bỏ qua; sau chỉnh bố cục: 22 đạt (nhóm liên quan, gồm 2 test mới). Startup scope 0 unresolved, compileall đạt.
- Chưa chạy lại toàn bộ sau sửa GUI cuối; chưa nghiệm thu Qt/Windows, Gemini API thật hoặc VieNeu inference thật. ZIP mã nguồn, không chứa môi trường/model.
