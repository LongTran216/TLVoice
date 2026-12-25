# RC154 – Global Resource Director

## Cách hoạt động
- Giữ cấu hình engine và model người dùng. CPU dựa trên profile, affinity và RAM khả dụng. Preview yêu cầu một thread khi đang có lease AI hoặc đang đợi lease; tác vụ preview đã khởi chạy không bị dừng.
- Khóa model tái nhập trong một tiến trình. Cache model nhận dạng vùng được thu hồi ở biên tác vụ; timer cũ không thu hồi lease mới.
- PCM dùng chung cache khi bật checkpoint; khóa theo nhóm trong một tiến trình ngăn giải mã trùng khi cùng nguồn và thư mục cache. Không phải cache chung mọi tiến trình.
- GUI tự đợi nếu một tiến trình khác đang giữ khóa, tối đa 60 giây; nút dừng vẫn dùng được. Không xóa lock file, không buộc dừng tiến trình khác. Nếu quá hạn, hiển thị lỗi để người dùng thử lại. API giữ chế độ từ chối ngay.
- Khi RAM đo được dưới 512 MiB, thu gom rác một lần tại biên cấp model, đo lại, chỉ tiếp tục nếu đủ ngưỡng. Nếu vẫn thấp, dừng an toàn; ngưỡng này không bảo đảm mọi model có đủ RAM. Không tự hạ chất lượng.
- Báo cáo `projects/quality_reports`: `process_resource_delta` là thống kê trong tiến trình, có thể gồm hoạt động đồng thời; không phải chi phí riêng từng model.

## Nghiệm thu Windows
Chạy VERIFY.bat; thử cùng video, model và chế độ bằng BENCHMARK_SUITE.bat ở RC153 và RC154. Kiểm tra GUI khi tài nguyên bị giữ bởi tiến trình VNVoice khác; hủy trong lúc đợi, xác minh không ghi đầu ra. So sánh CER/WER, timecode, RAM đỉnh và thời gian. Chưa nghiệm thu Windows hay benchmark model thật trong môi trường phát triển.
