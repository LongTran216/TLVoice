RC587 – Adaptive Recognition Quality Director (ứng viên mã nguồn)
- Ưu tiên kiểm chứng nội câu ngắn trước trong chế độ thường, sau vùng trống và câu yếu; giữ nguyên ưu tiên high_recall. Thống nhất khóa sắp xếp giữa bước lập hàng đợi và bước phân tích âm học.
- Đối chứng giả lập: ngân sách 4 giây, câu dài 3 giây và câu ngắn 1 giây; RC587 dùng 2 giây cho hai lượt đồng thuận của câu ngắn, giữ câu dài trong báo cáo hoãn. Không tự thay đổi phụ đề gốc. Thay đổi đánh đổi ưu tiên câu dài có thể có giá trị cao hơn; chưa có benchmark model thật.
- 32 kiểm thử chọn lọc đạt; 401 đạt, 1 bỏ qua, 4771 không chọn trong hồi quy mở rộng (20,52 giây). Hai nhóm có giao nhau. Chưa chạy hồi quy toàn bộ, GUI/DPI, RAM hoặc suy luận AI thật Windows. Không thêm model/thư viện.
- 1186 tệp Python qua AST.
