# RC467 — AI Review Reliability (thử nghiệm)

## Thay đổi
- Kiểm chứng lượt hai chỉ yêu cầu những ID có đề xuất hợp lệ ở lượt một, vẫn giữ toàn cảnh và không tiết lộ tên đã đề xuất. Giảm số mục cần sinh ở lượt hai; chưa đo tốc độ thực tế.
- Kiểm tra kiểu dữ liệu từng phần tử và dẫn chứng trước khi ghi checkpoint. SQLite lỗi đọc/ghi hoặc không mở được: tiếp tục không cache, báo rõ mất khả năng khôi phục.
- Báo số câu vượt giới hạn ngữ cảnh; không còn báo hoàn tất toàn bộ một cách mơ hồ. Câu quá dài vẫn cần xử lý thủ công.
- Báo hết ngân sách, phân loại lỗi và tránh thông báo đã lưu checkpoint khi chưa xác nhận.
- Benchmark bổ sung đối chiếu cặp trên cùng nhãn vàng: số sửa đúng, sửa sai, chênh lệch ròng, accuracy/precision và offset không khớp. Từ chối nhãn trùng hoặc sai văn bản (nếu cung cấp trường text).

## Cài đặt
Giữ Python và model như RC466, không có phụ thuộc mới. Nếu chưa cài model, chạy INSTALL_AI.bat rồi VERIFY_AI.bat. Dùng RUN.bat hoặc START_VNVOICE.vbs như cũ. Khi chuyển thư mục phần mềm, giữ lại model/runtime đã cài theo cấu trúc cũ. Chính sách cache v2 không tái sử dụng phản hồi v1 của RC466; lần đầu sẽ chạy lại. Không xóa tự động cache cũ. Giữ dữ liệu dự án riêng và sao lưu trước khi thử nghiệm.

## Nghiệm thu
676 kiểm thử chọn lọc RC4xx đạt trên Linux/Python 3.13.5, trong đó 7 kiểm thử mới. Không có model thật hoặc Windows/Python 3.11 trong môi trường kiểm thử. Chưa đo tốc độ inference, RAM, chất lượng trên bộ nhãn thật, GUI/DPI, hoặc toàn bộ bộ test. Không bật AI mặc định. Các chức năng khác giữ nguyên.

Tồn đọng: bộ nhớ ngữ nghĩa xuyên chương, giao diện quản lý model tại Cài đặt, xử lý câu vượt ngữ cảnh, nghiệm thu thật trên Windows và benchmark có nhãn độc lập. Không tuyên bố đã hoàn thiện toàn bộ RC466/RC467. Đây là gói mã nguồn, không kèm model/venv/runtime offline.
