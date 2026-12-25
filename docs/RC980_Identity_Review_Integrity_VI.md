# RC980 – Kiểm chứng đề xuất phân vai
- Nền: RC979; không thêm model hoặc phụ thuộc.
- Nếu một dòng có nhiều kết quả đối chứng, không chọn kết quả cuối; đánh dấu duplicate_acoustic_verdict.
- Khi báo cáo nhân vật bị chia/gộp nhầm, yêu cầu ít nhất một cặp quan hệ danh tính có các khoảng chứng cứ không chồng lấn. Khoảng tiếp giáp hợp lệ. Chỉ báo cáo để duyệt, không ghi đè nhãn.
- Chính sách bảo thủ: nếu tập mẫu đã chọn chồng lấn, có thể bỏ qua cảnh báo dù tồn tại tập mẫu khác hợp lệ. Không thay đổi thuật toán chọn mẫu hay ngưỡng model.
- 26 kiểm thử trực tiếp; 517 kiểm thử hồi quy chọn lọc (bao gồm nhóm trực tiếp một phần), 28,67 giây. Xem reports/rc980*.log.
- Chưa hoàn thành toàn bộ hồi quy dang dở RC979 theo đúng danh sách cũ; chưa nghiệm thu DER, model thật, Qt, Windows 11/DPI. Không công bố tăng tốc hay tăng độ chính xác thực tế.
