# RC1082 – tích hợp lịch phục hồi tự động (ứng viên mã nguồn)

Mã ứng dụng vẫn là 18.0.264rc1082. Bản này hoàn thiện phạm vi chia sẻ bằng chứng lập lịch giữa “Tự động có duyệt”, “Hoàn thiện từng bước” và “Thu thập tự động/Duyệt tập trung”. Không phải RC1083, không phải bản production hoặc Portable Offline.

## Hành vi
- Dùng chung phần hình học vùng đích chưa thử: trừ lịch sử theo snapshot chính xác trước khi lập lịch. Vùng đích không được mở rộng trở lại vùng đã thử; worker vẫn có thể dùng ngữ cảnh giải mã xung quanh theo chính sách của nó.
- Thu thập tự động cố định phần lịch sử thực sự giao với vùng thiếu; lưu lịch trước khi gửi worker. Tiếp tục phiên không lập lại toàn bộ lịch sau mỗi batch. Khi tải lại, kiểm tra lịch một lần với nguồn/bản đồ/cue và xác minh lịch sử chưa bị đặt lại.
- Đề xuất còn chờ, vùng bị từ chối và worker chưa hoàn tất không được xem là đã kiểm chứng. Cờ hoàn tất balanced tách khỏi mức bao phủ; deep retry không tự chứng nhận balanced.
- Sau thu thập hoàn tất không có đề xuất, hoặc giao dịch duyệt thành công, chỉ công bố vùng đủ bằng chứng. Khi chỉ thêm cue, có thể chuyển bằng chứng sang trạng thái mới sau khi kiểm tra lại phạm vi; nếu đổi timecode/chữ hoặc cấu hình thì không chuyển. Không dùng bằng chứng lập lịch để kết luận im lặng hoặc đúng nội dung.
- Vùng được bỏ qua do đã thử trước vẫn hiển thị trong chi tiết nghe đối chiếu. Giữ nút chọn toàn bộ và cơ chế duyệt; các tác vụ phục hồi vùng thủ công vẫn là yêu cầu chạy lại chủ động.
- Phiên thu thập cũ không có khóa bản đồ giữ lịch cũ khi tiếp tục nhưng không công bố bằng chứng worker chưa có phiên bản vào lịch chung. Muốn dùng lịch mới, hủy phiên cũ và bắt đầu phiên thu thập mới.

## Kết quả đối chiếu
Kịch bản mock worker và hình học ba vùng 1 giây:
- Chuyển từ tự động có duyệt sang thu thập: 4.000 ms đích (bản trước, gồm cả padding) → 2.000 ms.
- Phần đích trực tiếp trùng vùng đã thử: 1.000 ms → 0 ms.
- Sau thu thập hoàn tất với worker balanced đủ báo cáo nhưng không có câu mới: lập lịch lại từ chế độ tự động 3.000 ms → 0 ms; vùng nghi thiếu vẫn cần nghe.
- Trong kiểm thử 21 lần kiểm tra cùng lịch trong cùng phiên, lịch được lập đúng một lần. Sau tải lại checkpoint, kiểm tra lại một lần. Đây không phải số đo thời gian chạy CPU thực.

## Tái lập kiểm thử
Giải nén ba bản trước đó ở thư mục riêng: RC1081, RC1082 gốc, RC1082 Completion Integrity (ngay trước bản này). Sau khi cài môi trường Windows:

```bat
VERIFY_RC1082.bat --baseline "D:\RC1081\VNVoice" --session-baseline "D:\RC1082_goc\VNVoice" --mixed-baseline "D:\RC1082_completion\VNVoice"
VERIFY_RC1082_FULL.bat
```

Báo cáo hiện hành: reports/rc1082_integrated/acceptance.json; đối chiếu mới: mixed_benchmark.json trong cùng thư mục. Các thư mục rc1082 và rc1082_completion là lịch sử của hai bản trước, không đại diện cho mã hiện tại.

Không có môi trường Windows, các model trọng số và video có transcript chuẩn để kiểm thử thực; chưa có pytest/PySide6 trong môi trường Linux dùng kiểm thử. Vì vậy chưa chứng minh CER/WER, tốc độ nhận dạng thực, RAM CPU-only 16GB, DPI, full regression hoặc portable offline. Không chuyển RC khi các cổng này chưa được nghiệm thu.
