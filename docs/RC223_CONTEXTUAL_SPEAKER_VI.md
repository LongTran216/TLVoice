# RC223 – Contextual Speaker Director

- Dùng chung phép quét hai lượt để loại khoảng thoại xung đột giữa các nhân vật. Không coi hai khoảng chỉ tiếp xúc ở biên là chồng lấn. Độ phức tạp O(n log n), không cần lặp qua toàn bộ nhân vật cho mỗi ứng viên.
- Tìm vị trí mẫu embedding độc lập bằng tìm kiếm nhị phân trên các khoảng đã chọn, giữ thứ tự ứng viên và quy tắc lấy mẫu cũ. Chi phí chèn danh sách vẫn có thể tuyến tính.
- Khi lấy mẫu cao độ, ghép khoảng cùng vai liền sát hoặc chồng nhau sau khi loại xung đột. Không nối qua khoảng nghỉ. Câu phụ đề và timecode không thay đổi. Không nới ngưỡng cao độ hoặc ngưỡng đồng thuận.
- 500 bộ khoảng ngẫu nhiên so với đối chiếu trực tiếp; 100 bộ kiểm tra chọn mẫu embedding với thuật toán tham chiếu. Kiểm tra thêm câu ngắn và vùng xung đột. Hồi quy chọn lọc 85 đạt, 1 bỏ qua.
- Chưa benchmark Sherpa/Whisper thật; không tuyên bố cải thiện tỷ lệ nhận dạng nam/nữ. Chưa bổ sung suy luận ngữ cảnh hội thoại bằng mô hình, chưa nghiệm thu Windows hoặc toàn bộ suite. Không thay đổi quota/RAM/hiệu ứng phụ đề. Không thêm dependency.
