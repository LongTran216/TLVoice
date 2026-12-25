# RC917 – Điều phối phục hồi theo bằng chứng checkpoint

Bằng chứng raw cache hợp lệ được chiếu lại vào vùng hiện tại. Chỉ ghi khi có route đã biết và yêu cầu không phải cache-only. Ghi cả kết quả không tăng độ phủ. Thứ tự ưu tiên: quan sát mới, replay, lịch sử duyệt. Nếu một tầng không đủ đối chứng, giữ thứ tự gốc; không trộn các tầng. Ngưỡng chênh lệch độ phủ 50 điểm phần trăm giữ nguyên. Không tự xác nhận lời thoại, không loại bỏ ứng viên, không tăng ngân sách ASR.

Kiểm thử mô phỏng: hai vùng cache (một thành công, một không cải thiện), hai vùng mới cạnh tranh một lượt retry. Engine ưu tiên route thành công; tổng 3 lượt ASR gồm 2 primary và 1 raw. Không đo CER/WER hoặc thời gian suy luận thực tế. Giao diện không thay đổi.
