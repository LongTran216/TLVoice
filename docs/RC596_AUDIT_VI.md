# RC596 – Shared Speaker Segmentation (ứng viên mã nguồn)
- Tách lời thoại theo người nói dùng timestamp hợp lệ trong phiên trước khi gọi ASR vùng. Chỉ loại khỏi hàng đợi các câu có đề xuất vượt qua toàn bộ kiểm tra hiện hành; cache thiếu hoặc sai cấu hình vẫn nhận dạng vùng. Không thay đổi giới hạn ASR bổ sung 32 vùng / 120 giây.
- Truyền thư mục checkpoint PCM và tùy chọn sửa cụm Sherpa từ giao diện phân vai vào tác vụ tách; tận dụng cache Sherpa hiện có nếu khóa khớp. Không tái sử dụng trực tiếp nhãn vai, vẫn cần phân vai sau tách. Không tự áp dụng đề xuất.
- 260 kiểm thử chọn lọc đạt, 2 bỏ qua. Chưa kiểm thử GUI Windows, model thật hoặc hồi quy toàn hệ thống. Chưa hợp nhất hai tác vụ thành một, chưa CTC, không thêm model/thư viện.

Đối chứng giả lập 2 câu: cache đầy đủ 0 lượt gọi ASR vùng; cache một câu 1 lượt với 1 vùng; cache sai hoặc tắt tiếp tục: 1 lượt với 2 vùng. Không đo thời gian suy luận thực.
