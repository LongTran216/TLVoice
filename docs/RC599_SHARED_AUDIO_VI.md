# RC599 – Unified Raw Audio Cache (ứng viên mã nguồn)
- Mở rộng cache audio nguyên bản dùng chung giữa Tạo giọng, Tạo giọng dài/Nghe thử qua pipeline GUI, Lồng tiếng và audiobook offline. Opt-in `VNVOICE_TTS_SHARED_AUDIO=1` và `HF_HUB_OFFLINE=1` cho các tác vụ thường; cần đủ model cục bộ. Audiobook giữ cơ chế chọn cache riêng.
- Cache theo văn bản chính xác, preset, SHA-256 mẫu giọng và hồ sơ model; không phụ thuộc tốc độ hậu xử lý, timecode hoặc định dạng đầu ra. Dùng lại cache trước khi suy luận; giữ checkpoint riêng, không thay đổi nội dung hoặc tốc độ giọng tự nhiên RC598.
- Ràng buộc danh tính model lúc nạp/suy luận đối với pipeline dùng cache. Kiểm tra nguồn và model trước khi lưu. Tách namespace v2 để tránh kế thừa cache cũ chưa ràng buộc model đầy đủ. Cache mới giới hạn 1 GiB/2048 WAV, không tự xóa cache cũ hoặc dữ liệu dự án; khi đầy sẽ bỏ qua lưu mới.
- Tạo lại câu/đoạn cưỡng bức và retry chất lượng không dùng cache chung; pipeline dài có kiểm chứng transcript không tự bật cache. Lồng tiếng báo riêng số lần cache chung và số câu phải tạo mới. Cache SDK đặc trưng giọng RC598 vẫn thử nghiệm riêng.
- 198 kiểm thử chọn lọc đạt (10,80 giây). Chưa nghiệm thu GUI Windows, benchmark VieNeu thật, peak RAM, chất lượng nghe hoặc hồi quy toàn hệ thống. Không thêm model/thư viện. Không bật cache mới mặc định.

## Bật thử nghiệm trong PowerShell (chỉ khi model đã tải đủ)
```powershell
$env:HF_HUB_OFFLINE = "1"
$env:VNVOICE_TTS_SHARED_AUDIO = "1"
uv run --link-mode=copy vnvoice
```
Tắt: đóng ứng dụng, `Remove-Item Env:VNVOICE_TTS_SHARED_AUDIO -ErrorAction SilentlyContinue` và `Remove-Item Env:HF_HUB_OFFLINE -ErrorAction SilentlyContinue` nếu trước đó không dùng offline. Cache chứa WAV giọng thực tế trên đĩa cục bộ. Không tự xóa cache v1 hoặc v2. Việc quét hồ sơ model, băm mẫu và xác minh WAV có chi phí, nên chưa bật mặc định. Chỉ dùng khi model đã tải đủ; biến HF_HUB_OFFLINE ảnh hưởng các tác vụ Hugging Face khác.

## Đối chứng
Bộ test giả lập chứng minh một lần tạo giọng đơn có thể cung cấp cùng WAV thô cho hai lần lồng tiếng tốc độ khác nhau; tạo lại cưỡng bức gọi model mới. Đổi model, thiếu offline hoặc tắt cache không tái sử dụng. Kiểm tra giữ nguyên output nếu model thay đổi trong lúc tạo. Chưa xác nhận tốc độ/giọng thật. Cache chưa hợp nhất mọi đường preview và retry, chưa có tự động dọn quota.
