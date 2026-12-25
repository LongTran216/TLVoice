# RC1066 – Narrative Engine 2.2 (ứng viên nghiên cứu)

Nền: Engine 2.1. Tái sử dụng SQLite DiskEvidence thay vì thêm hệ thống lưu trữ. Với đường đọc theo thứ tự, lưu giả thuyết tên đã được hai lượt AI đồng thuận cùng các vị trí nguyên văn có thể kiểm tra. Không coi giả thuyết là dữ kiện. Danh tính tạm chưa được tự động hợp nhất. Truy xuất cùng cảnh, trước câu mục tiêu, theo tên liên quan hoặc tối đa 24 phân đoạn gần trước khi không khớp tên. Bằng chứng từ tương lai bị loại. Giới hạn ba mục, 650 ký tự JSON (8K), 350 (4K), bỏ trùng trích dẫn. Lượt tác giả không nhận giả thuyết lịch sử. Trích dẫn ngoài context không được chấp nhận chỉ vì nằm trong bộ nhớ. Giảm phần ngữ cảnh tùy chọn khi vượt ngân sách token.

Checkpoint: đổi policy v17 do prompt thay đổi. Khi chạy lại, dựng lịch sử từ đầu theo các phản hồi cache hợp lệ, không tái sử dụng giả thuyết cũ như dữ kiện. Không chạy đồng thời nhiều tác vụ ghi cùng DB. Trường hợp hai đáp án hợp lệ về trích dẫn nhưng khác tên: đưa vai tự động về Chưa xác định, đánh dấu mâu thuẫn, giữ tên trước đó và cả phản hồi trong báo cáo. Vai thủ công được bảo vệ. Đồng thuận không phải chứng minh đúng ngữ nghĩa.

Kiểm thử: VERIFY_RC1066.bat. 531 test chuyên biệt đạt trên Linux; không phải nghiệm thu GUI Windows. Đối chứng bằng văn bản Test(2).zip gốc, cung cấp sẵn 35 nhãn tham khảo còn bỏ ngỏ, toàn bộ 276 nhóm/2660 câu, 552 yêu cầu provider giả lập mỗi cấu hình. Cả hai cấu hình đạt 25/35, không cải thiện kết quả phân vai trong phép thử. Khi bật bộ nhớ: lưu 25 giả thuyết, 10 nhóm nhận thêm ngữ cảnh. Không có Qwen/GGUF thật trong môi trường kiểm thử. Chưa đo RAM thật, tốc độ inference hoặc chất lượng ngữ nghĩa. Không cần model mới nếu đã cài Qwen hiện có.

Chạy đối chứng luồng dữ liệu: BENCHMARK_RC1066_ENGINE22_HISTORY.bat "D:\Test(2).zip"

Chạy Qwen thật, tắt/bật lịch sử (cả hai giữ truy xuất bằng chứng): BENCHMARK_RC1066_ENGINE2.bat "D:\Test(2).zip" --reference 89 --history-ablation --budget 100

Báo cáo Qwen: reports\rc1066_engine2_real.json. Nhãn tham khảo chưa được người dùng xác nhận, không xuất hiện trong prompt inference. Cần nghiệm thu model thật trước khi công nhận nâng cấp chất lượng. Không phải bản Portable Offline sản xuất.
