# RC1066 – Narrative Engine 2.3 / Source Ownership (ứng viên)

Nền: Engine 2.2. Sửa trực tiếp đường phân vai offline, không chỉ bổ sung hạ tầng Qwen. `story_source_ownership.py` nhận diện thẻ phát ngôn đứng trước dấu trích dẫn, tách chủ thể ngữ pháp/tên người sở hữu giọng hoặc trạng thái cơ thể khỏi đối tượng hành động. Tên ngoài chỉ mục cũ được chấp nhận khi xuất hiện lặp lại trong lời dẫn đã che phần trích dẫn. Chủ thể mới, lời nói giả định, người nói lồng trong mệnh đề, bằng chứng trực tiếp đối lập và lời gọi chính người nói đều được kiểm tra. Trường hợp còn nghi ngờ giữ trạng thái chờ duyệt. Đây là phân tích ngữ pháp theo các lớp từ và điều kiện, không phải NLP tổng quát.

Kết quả vai mới luôn là suggested; không ghi đè vai xác nhận/manual. Chỉ sửa đề xuất tự động yếu khi có chủ thể trực tiếp không đối lập; các xung đột khác chuyển về pending. Engine 2.3 cũng dùng bằng chứng chủ thể mới khi đối chứng AI; không đưa đáp án offline vào prompt đọc độc lập. Chính sách checkpoint v18 đổi do bộ kiểm chứng thay đổi. Không yêu cầu thêm model, không thay đổi cấu hình RAM Qwen. Vai đã xác nhận không tự động thay đổi.

## Nghiệm thu

- 557 kiểm thử chuyên biệt trên Linux, gồm 531 kiểm thử kế thừa và 26 mới. Không phải toàn bộ bộ kiểm thử ứng dụng.
- Chạy thực tế hai mã nguồn tách riêng, luân phiên 3 lượt trên Test(2).zip gốc: 637.185 ký tự, 5.949 phân đoạn, 2.660 lời thoại và suy nghĩ; bảo toàn nguồn. 1.860 → 1.767 câu chưa xác định; 93 vai đề xuất mới, 1 vai sửa (Lý Quý → Lưu Ngự), 0 thu hồi. Thời gian trung vị 3,724 → 4,233 giây. Không đánh đồng bao phủ với độ chính xác.
- 26 nhãn tham khảo: khớp 11 → 17, chưa xác định 14 → 9, sai 1 → 0. 89 nhãn: khớp 54 → 55, chưa xác định 35 → 34, sai 0 → 0. Nhãn do trợ lý tạo và đã được dùng để định hướng phát triển, không phải dữ liệu holdout độc lập. Không công bố độ chính xác toàn truyện.
- Qwen thật/GGUF không có trong môi trường; không đo inference/RAM/GUI Windows 11. Còn 1.767 câu chưa xác định, chưa đạt mục tiêu hoàn thiện.

## Lệnh

`VERIFY_RC1066.bat`

`BENCHMARK_RC1066_ENGINE23.bat "D:\Test(2).zip" "D:\VNVoice_RC1066_Narrative_Engine22_History_Candidate.zip"`

Báo cáo `reports\rc1066_engine23_benchmark.json` gồm thay đổi kèm vị trí và lời dẫn nguyên văn. Dùng đúng source để đối chiếu các tập nhãn tham khảo.

Đo Qwen thật: `BENCHMARK_RC1066_ENGINE2.bat "D:\Test(2).zip" --reference 26 --budget 100`

Bản ứng viên mã nguồn, không phải Portable Offline đã nghiệm thu.
