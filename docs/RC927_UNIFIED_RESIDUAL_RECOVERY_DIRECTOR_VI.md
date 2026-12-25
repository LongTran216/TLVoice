# RC927 – Unified Residual Recovery Director

Nâng cấp trực tiếp RC926. Bổ sung tái sử dụng chứng cứ rút ngắn từng phần cho vùng đơn khi ngân sách cạn, và bổ sung các cue không chồng lấn sau khi đọc checkpoint chuẩn hoặc nhận dạng ngữ cảnh chuẩn mới. Ưu tiên kết quả chuẩn, không cắt cue mâu thuẫn. Dùng lại kiểm chứng PCM và liên kết RC926; không thay đổi ngân sách, model hay giao diện. Tách số liệu vùng phủ từ chứng cứ cũ khỏi đánh giá chiến lược suy luận mới.

Kiểm thử mới: tái sử dụng 300 ms/500 ms khi ngân sách bằng 0; hợp nhất 200 ms từ ngữ cảnh chuẩn với 300 ms từ ngữ cảnh rút ngắn, giữ kết quả khi mở lại; bỏ qua liên kết sai; bảo toàn câu đầy đủ mới. Xem reports/rc927_regression.log. Kiểm thử giả lập, không chứng minh độ chính xác hay tốc độ model thật.

Giới hạn: chưa mở rộng cắt đệm PCM gốc, chưa thống nhất mọi nhánh vùng đơn/đa vùng; khi ngân sách dương nhưng không đủ cho ngữ cảnh mới vẫn giữ quy trình cũ. Chưa benchmark model thật, toàn bộ suite hoặc DPI Windows. ZIP mã nguồn không chứa runtime/model offline.
