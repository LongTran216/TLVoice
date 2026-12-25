# RC1066 Narrative Understanding Engine 2.0 — ứng viên kiểm chứng

## Cách dùng

1. Mở chương truyện trong tab Truyện dài. Chọn **Đọc hiểu & phân vai AI** (nút chính mới). Không phải bấm Phân tích offline trước. Cần model Qwen đã cài bằng INSTALL_AI.bat. Không thay đổi model hoặc runtime của Revision P.
2. Mặc định Toàn truyện, 2.000 lượt tối đa, RAM tự động 8K, KV FP16. Đây là giới hạn lượt gọi, không bảo đảm hoàn tất nếu context phải chia thêm. CPU có thể chạy lâu. Chọn ngân sách nhỏ để thử nghiệm.
3. Hai lượt đọc độc lập trả lời cùng tập mục tiêu; chỉ vai thủ công đã xác nhận xuất hiện dưới dạng mốc đáng tin. Tên mới có thể lấy trực tiếp từ nguyên văn, không bị giới hạn bởi danh sách tên đã phát hiện. Danh xưng chưa rõ tên được gắn ID theo vị trí nguồn; chưa tự hợp nhất xuyên cảnh.
4. Hai lượt đồng thuận + trích dẫn hợp lệ + không có xung đột chủ thể trực tiếp => đề xuất, không xác nhận tự động. Nếu không đồng thuận, giữ kết quả offline trước đó (nếu có) để duyệt, không coi là đã được AI kiểm chứng. Bộ phân tích offline vẫn được chạy đầu tiên để tách phân đoạn, bảo toàn vai xác nhận và làm fallback; vai tự động không được gửi làm đáp án. Nút Phân tích offline và kiểm chứng AI cũ vẫn có thể dùng riêng.
5. Khi bật checkpoint, raw replies được lưu riêng trong `.narrative-v2.sqlite3` và báo cáo lần chạy gần nhất trong `.last-report.json` cạnh checkpoint. Có thể chứa lời thoại/trích dẫn; giữ dữ liệu nội bộ. Bấm lại nút để tiếp tục nếu nguồn, thiết lập và model không đổi. Không ghi đè xác nhận thủ công.
6. Nếu thiếu model hoặc AI không chạy hết, giao diện báo rõ trạng thái chưa hoàn thành; kết quả fallback không được gọi là kết quả đọc hiểu AI. Phiên bên ngoài không xác minh được danh tính không dùng checkpoint có kiểm chứng.

## Kiểm thử và đối chứng

`VERIFY_RC1066.bat` — 512 kiểm thử chuyên biệt trên Linux đã đạt; chưa chạy GUI Windows.

`BENCHMARK_RC1066_ENGINE2.bat "D:\Test(2).zip" --both` — đối chứng trực tiếp hai phương pháp trên 26 nhãn tham khảo; kế hoạch 7 nhóm mỗi phương pháp ở 8K, tối đa 14 lượt mỗi phương pháp nếu không chia lại. Mặc định ngân sách 40 cho mỗi phương pháp. Bỏ `--both` nếu chỉ chạy Engine 2.0. Báo cáo `reports\rc1066_engine2_real.json`. Nhãn tham khảo không được gửi tới model. Có thể dùng `--plan-only` để lập kế hoạch không chạy Qwen.

Trên bộ truyện đã cung cấp: 2.660 lời thoại/suy nghĩ, 276 nhóm Engine 2.0 so với 2.379 câu/254 nhóm của P. Kiểm tra kế hoạch 26 câu: 26/26 vào phạm vi Engine 2.0, 22/26 vào phạm vi P. Provider giả lập luôn từ chối đã hoàn thành 276 nhóm/552 lượt, không gán thêm vai, bảo toàn nguồn. Các test có phản hồi dựng sẵn chỉ chứng minh đường xử lý chấp nhận/chặn dữ liệu, không chứng minh năng lực Qwen. Không có model thật trong môi trường kiểm thử; không có số liệu RAM, tốc độ inference hoặc độ chính xác mới.

## Phạm vi chưa hoàn thành

Chưa nghiệm thu chất lượng model, chưa triển khai bộ nhớ ngữ nghĩa xuyên chương cho đường Engine 2.0; các tính năng bộ nhớ SQLite cũ vẫn giữ trong đường kiểm chứng legacy, còn Engine 2.0 lưu checkpoint và báo cáo, không đưa giả thuyết cũ vào prompt. Chưa liên kết ID tạm thành tên thật tự động; việc một tên xuất hiện trong trích dẫn không chứng minh người nói, hai lượt cùng model có thể đồng thuận sai. Cần nghiệm thu với nhãn độc lập và báo cáo Qwen thực tế trước khi thay bản ổn định. Tập 26 nhãn đã được đọc để nghiên cứu lỗi, không phải holdout độc lập. Không có cam kết chính xác 100%.
