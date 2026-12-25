# RC1082 – kiểm tra toàn vẹn phiên phục hồi (ứng viên mã nguồn)

Mốc phiên bản ứng dụng giữ nguyên 18.0.264rc1082. Đây là bản hoàn thiện phạm vi điều phối phiên, không phải RC1083 hoặc bản đã nghiệm thu production.

## Phạm vi
- Hai lối vào “Tự động có duyệt” và “Hoàn thiện từng bước” dùng cùng khóa checkpoint: nguồn, model/cấu hình, bản đồ lời nói, cue, độ nhạy, dòng khóa. Bằng chứng đã thử gồm lượt rỗng hoàn tất và vùng đã xác nhận từ lượt duyệt; không coi là im lặng, không tự sửa chữ.
- Không kế thừa checkpoint lượt duyệt của RC1082 cũ có khóa yếu hơn. Các lượt rỗng theo khóa chính xác hiện có vẫn được đọc; trạng thái dừng cũ một mình không đủ để bỏ lượt phục hồi.
- Bằng chứng vùng đã xác nhận được chuyển sang snapshot mới chỉ trong luồng áp dụng đề xuất đã duyệt; vùng chưa duyệt hoặc worker chưa hoàn tất không được đánh dấu đã thử. Đặt lại phiên xóa cả hai loại bằng chứng trên snapshot hiện tại.
- Kiểm tra bản đồ lời nói khi callback worker và sau duyệt; không dùng kết quả cũ nếu bản đồ đổi. Sau tác vụ sửa thời gian/nội dung, đánh giá lại tình trạng phục hồi trước khi ghi checkpoint.
- Thu thập tập trung kiểm tra lịch vùng gốc kể cả sau lượt thử bổ sung; chế độ này vẫn có lịch thu thập đề xuất độc lập, chưa hợp nhất toàn bộ mọi bộ nhận dạng.

## Tái lập kiểm tra
Giải nén RC1081 nguyên gốc và RC1082 nguyên gốc (trước bản này) ở hai thư mục riêng. Trên Windows đã cài môi trường dự án, chạy:

```bat
VERIFY_RC1082.bat --baseline "D:\RC1081\VNVoice" --session-baseline "D:\RC1082_goc\VNVoice"
VERIFY_RC1082_FULL.bat
```

Báo cáo hiện hành ở `reports/rc1082_completion/`. `reports/rc1082/` chứa báo cáo lịch sử của RC1082 gốc, không đại diện cho mã nguồn hiện tại.

Kiểm tra vi mô trên Linux/Python 3.12, PCM và provider mô phỏng, không đo CER/WER, tốc độ model thật, RAM trên CPU 16GB, DPI Windows, FFmpeg/TTS thực, Portable Offline hoặc toàn bộ pytest. Không xác nhận chất lượng nhận dạng tuyệt đối. Cần hoàn thành các cổng này trước khi phát hành chính thức hoặc chuyển sang RC1083.

## Kịch bản đối chiếu lịch phục hồi
Với ba vùng mỗi vùng 10 giây, khi hai vùng đã có bằng chứng xác nhận ở hai luồng khác nhau, RC1082 gốc lập lại 20 giây; bản này lập 10 giây chưa thử. Sau một lượt chấp nhận sửa phụ đề kết hợp bằng chứng cũ, kết quả tương tự. Đây là thời lượng đích được lập lịch; không phải tốc độ chạy thật tăng 2 lần.
