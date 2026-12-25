# RC992 – Điều phối phục hồi ASR theo vùng còn thiếu và chi phí thực tế

Nâng cấp từ RC991. Khi ngân sách hạn chế, bộ nhớ chiến lược không còn được phép ưu tiên một vùng chỉ vì tỷ lệ phục hồi lịch sử cao hơn. Vùng thay thế phải có tổng thời lượng mục tiêu còn thiếu không nhỏ hơn vùng đầu hàng đợi và chi phí context được phép nhận dạng không lớn hơn. So sánh sử dụng phần dư hiện tại (tối thiểu 200 ms) và chi phí sau khi kiểm tra cắt đệm im lặng. Không loại bỏ ứng viên; vẫn dùng thứ tự cơ sở và các cơ chế xếp hạng hiệu suất/chi phí hiện có. Không đổi ngân sách, model hay ngưỡng chấp nhận phụ đề. Chỉ tính chi phí ứng viên cùng route trong cơ chế xếp hạng chi phí; tránh đọc chứng cứ đệm cho route không liên quan.

Báo cáo `adaptive_raw_memory_incomparable` đếm các lần loại khỏi so sánh lịch sử (có thể lặp qua nhiều vòng lập kế hoạch), không phải số vùng bị loại khỏi nhận dạng.

## Kiểm thử

- A/B với model giả lập, bốn vùng và ngân sách bảy lượt gọi: RC991 chọn vùng 200 ms ở lượt cuối, RC992 giữ vùng 800 ms. Tổng thời lượng đề xuất phục hồi 700 → 1300 ms, cùng bảy lượt gọi; context suy luận tăng 0,6 giây trong ví dụ. Model giả lập trả đúng vùng được chọn; không phải phép đo WER hoặc độ chính xác model thật.
- 56 bài hồi quy nhóm trực tiếp và liên quan; 105 bài nhóm mở rộng chọn lọc khác; bốn bài RC992 chạy lại sau khi tinh chỉnh fixture A/B. Bộ mở rộng ban đầu hiển thị 100% nhưng không có tổng kết do bị ngắt, không tính vào số đạt.
- Chính sách bảo thủ có thể giữ một vùng ít triển vọng hơn nếu route lịch sử tốt không đáp ứng điều kiện so sánh. Chưa có benchmark hội thoại thực tế, WER/DER, Windows 11, Qt, DPI, tổng RAM hoặc toàn bộ suite.
- Không cần model mới hoặc thư viện mới. ZIP chỉ chứa mã nguồn, không bao gồm model/runtime offline.
