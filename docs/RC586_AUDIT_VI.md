# RC586 – Unified Internal Gap Recognition (ứng viên mã nguồn)

- Pipeline nhận dạng chọn lọc chính truyền internal_audit=True vào recover_selectively, bổ sung kiểm chứng nội câu có bằng chứng VAD trong chế độ thường. API độc lập mặc định không đổi; chế độ high_recall giữ chính sách cũ.
- Chỉ thêm câu không bị suspicious, có word timestamp hợp lệ, dài 0,3–12 giây; ưu tiên sau vùng trống và câu yếu. Không tự sửa lời thoại, cần hai lượt đồng thuận mới báo đề xuất.
- Giữ ngân sách cũ; có thể thêm lượt suy luận trong phạm vi ngân sách, không tuyên bố tăng tốc.
- 416 test đạt, 1 bỏ qua, 4754 không được chọn; 15,51 giây. Tám trường hợp mới và kiểm tra định tuyến tích hợp. 1185 tệp Python qua AST. Lượt đầu phát hiện test chính sách API cũ và giới hạn ngân sách; đã giữ mặc định API, chỉnh fixture và chạy lại nhóm chọn lọc. Chưa chạy hồi quy toàn hệ thống, GUI/DPI, RAM, model thật Windows. Không thêm model/thư viện.
