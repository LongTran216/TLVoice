# RC1066 – Narrative Engine 2.5 / Source State (ứng viên)

Nền: Engine 2.4. Mở rộng `story_source_ownership.py`, dùng chung bộ nhận diện chủ thể và tái sử dụng kết quả thu thập thẻ phát ngôn thay vì quét lại. Trạng thái chủ thể được tạo từ tên đã được xác định độc lập trong lời dẫn, duy trì qua các mệnh đề hành động/ trạng thái được hỗ trợ trong phạm vi cục bộ (tối đa 850 ký tự của chuỗi bằng chứng). Ngắt khi gặp câu không phân tích được, xuống dòng trống, dấu hiệu chuyển cảnh, chủ thể cạnh tranh, lời giả định hoặc lời dẫn mâu thuẫn. Một xuống dòng không tự động là đổi người. Bổ sung xử lý chức danh đứng trước tên thật và mệnh đề hành động có đối tượng rõ ràng. Không dùng vai được suy luận trước đó để tạo chủ thể; không mặc định người được nhìn là người nói.

Đây là các đề xuất yếu cần duyệt, không được dùng làm veto cứng đối với AI, không sửa vai cũ/đã xác nhận. Hiển thị loại bằng chứng `context-source-state` trong bộ duyệt. Cache AI policy v20 để không dùng nhầm kết quả từ cấu hình cũ.

## Kết quả
- 607 kiểm thử chuyên biệt (575 cũ + 32 mới).
- Hai lượt chạy luân phiên mỗi mã nguồn độc lập trên Test(2).zip: 637.185 ký tự, 5.949 phân đoạn, 2.660 lời thoại/suy nghĩ. Bảo toàn toàn bộ nguồn và vị trí. 1.756 -> 1.740 chưa xác định; 8 đề xuất theo chuỗi trạng thái/đại từ và 8 theo cấu trúc phát ngôn hữu hạn, không đổi hoặc thu hồi vai cũ. Mọi dẫn chứng thay đổi được kiểm tra khớp chính xác vị trí nguyên văn.
- Thời gian trung vị 3,801 -> 3,306 giây trên môi trường kiểm thử; chỉ hai lượt đo mỗi bản, chưa đủ kết luận hiệu năng ổn định trên Windows.
- Tập tham khảo 26 và 89 giữ nguyên 17/26 và 55/89 khớp, 0 sai trong hai tập; nhãn do trợ lý đọc và gán, không phải kiểm thử độc lập đại diện toàn truyện. Không tuyên bố 16 đề xuất mới đã được xác nhận chính xác bởi người dùng.
- Không thêm model. Chưa chạy Qwen thật, chưa đo RAM đỉnh, chưa nghiệm thu Windows 11 hoặc audiobook. Còn 1.740 câu chưa rõ vai, không phải bản nâng cấp hoàn thiện về chất lượng phân vai.

## Kiểm thử
`VERIFY_RC1066.bat`

`BENCHMARK_RC1066_ENGINE25.bat "D:\Test(2).zip" "D:\VNVoice_RC1066_Narrative_Engine24_Coreference_Candidate.zip"`

Báo cáo `reports\rc1066_engine25_benchmark.json` lưu toàn bộ thay đổi và nguyên văn dẫn chứng.

Đối chứng Qwen thật trên máy đã cài model (không cung cấp nhãn tham khảo cho Qwen):

`BENCHMARK_RC1066_ENGINE2.bat "D:\Test(2).zip" --reference 26 --both --budget 100`

Báo cáo `reports\rc1066_engine2_real.json`. Cần kết quả inference thật để đánh giá mô hình có giải quyết được các câu còn bỏ ngỏ hay không.
