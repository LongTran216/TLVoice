# RC1066 – Narrative Engine 2.4 / Source Coreference (ứng viên)

Nền: Engine 2.3. Mở rộng trực tiếp `story_source_ownership.py`, không tạo thêm engine độc lập. Nhận diện thẻ phát ngôn hoàn chỉnh ngay sau câu thoại trên cùng dòng; tên mới phải được lặp lại trong lời dẫn độc lập. Kiểm tra mâu thuẫn với chủ thể phía trước và phía sau. Đồng tham chiếu cục bộ chỉ áp dụng khi có trạng thái/hành động đóng, mang tên nhân vật, liền trước đại từ sở hữu câu phát ngôn. Không gán qua chuyển dòng, nhân vật cạnh tranh hoặc lời nói giả định. Đại từ chỉ bổ sung đề xuất cho câu chưa rõ vai, không dùng làm veto cứng đối với Qwen. Không thay đổi vai xác nhận. Chính sách cache v19 do bộ kiểm chứng trực tiếp thay đổi.

## Kết quả
- 575 kiểm thử chuyên biệt trên Linux (557 cũ + 18 mới).
- Chạy luân phiên hai lượt mỗi mã nguồn độc lập trên Test(2).zip: 637.185 ký tự, 5.949 phân đoạn, 2.660 lời thoại/suy nghĩ. Bảo toàn toàn bộ nguồn. 1.767 -> 1.756 chưa xác định; 10 đề xuất từ lời dẫn phía sau + 1 đại từ; không đổi/thu hồi vai cũ. Thời gian trung vị 3,452 -> 3,473 giây (hai lần đo, không kết luận hiệu năng chắc chắn).
- Tập nhãn tham khảo 26 và 89 giữ nguyên 17/26, 55/89 khớp, không có nhãn sai trong hai tập; không phải tập holdout độc lập. 11 thay đổi đã đối chiếu nguyên văn, chưa xác nhận bởi người dùng. Một lời thoại lặp trong văn bản nguồn được tính hai lần theo vị trí.
- Chưa chạy Qwen thật, chưa đo RAM đỉnh, chưa nghiệm thu Windows 11, chưa chứng minh độ chính xác toàn truyện. Không thêm model. Còn 1.756 câu chưa xác định: đây chỉ là cải tiến giới hạn, không phải phát hành hoàn thiện.

## Kiểm thử
`VERIFY_RC1066.bat`

`BENCHMARK_RC1066_ENGINE24.bat "D:\Test(2).zip" "D:\VNVoice_RC1066_Narrative_Engine23_Source_Ownership_Candidate.zip"`

Báo cáo `reports\rc1066_engine24_benchmark.json` lưu từng thay đổi và vị trí dẫn chứng.
