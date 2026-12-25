# RC900 – Strategy Outcome Intelligence
- Báo cáo theo phương pháp chính (theo route), cache chính/đơn/cũ, PCM gốc mới và cache PCM gốc. Ghi số nhóm, lượt decode mới, nhóm không tăng độ phủ, độ phủ tăng thêm (ms), thời gian xử lý lượt mới. Thời gian không phải benchmark đối chứng; lượt cache không đo thời gian.
- Tính trên các đề xuất vừa thêm, các vùng đích rời nhau tại thời điểm xử lý; không quét toàn bộ phụ đề để thống kê từng nhóm.
- Kiểm tra lại ngưỡng 200 ms sau khi áp dụng cache và ngay trước lượt PCM gốc mới. Vùng 100–199 ms còn lại vẫn được thống kê, không cấp lượt decode mới riêng.
- Hiển thị tổng hợp theo phương pháp trong báo cáo duyệt. Độ phủ không phải độ chính xác; không tự học hay thay đổi ngưỡng dựa trên số liệu chưa xác minh.
- 300 kiểm thử chọn lọc đạt (8.37s), 2 kiểm thử RC900 mới. Chưa benchmark ASR thật, RAM, Windows/Qt; không triển khai thumbnail/timeline/waveform PA4 hoặc hợp nhất toàn diện ASR/VAD/CTC.
