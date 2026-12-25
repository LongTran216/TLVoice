# RC73 – Unified Speech & Speaker Alignment

Nguồn: RC72. Thêm menu Kiểm tra / Căn chỉnh → Tách câu theo người nói (nguyên ngữ). Whisper word timestamps và Sherpa chạy tuần tự trong hàng đợi. Chỉ đề xuất tách câu chưa gán vai, không khóa, khớp nguyên văn (bỏ qua khoảng trắng), không chồng lấn và mỗi nhóm tối thiểu 300 ms. Điểm hỗ trợ >=0.70, không phải xác suất chính xác. Duyệt từng đề xuất; nhãn Sherpa chỉ để tham khảo, cần phân vai lại. Bảo toàn nội dung, tọa độ và hàng không sửa. Kiểm tra nguồn, trạng thái bảng và khóa trước áp dụng; hỗ trợ undo theo cơ chế editor hiện có.

Kiểm thử chọn lọc: 63 passed, 1 skipped. compileall src thành công. Engine giả lập trong kiểm thử mới. Không có PySide6; chưa kiểm tra GUI, inference thật, DER/CER hoặc Windows. Không đổi thuật toán CTC, chưa thêm forced alignment mới hay tích hợp batch/API, chưa tách bản dịch, chưa xử lý giọng đồng thời. RC72 model đối chứng vẫn tùy chọn. Không bổ sung thư viện.
