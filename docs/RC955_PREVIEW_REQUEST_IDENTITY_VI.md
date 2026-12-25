# RC955 – Canonical Preview Request Identity

Bốn cache media (overview thumbnails/audio, viewport thumbnails/audio) chuẩn hóa cách truyền đối số bằng chữ ký hàm, điền giá trị mặc định, giới hạn count 1–32 và bins 1–4096 trước khi tạo khóa RAM và gọi cache đĩa. Không thay đổi thuật toán decode, timecode hoặc waveform. Các cache generic giữ hành vi cũ. Cache đĩa tạo trước đó với đối số không chuẩn có thể miss một lần; không chuyển đổi dữ liệu cũ. Không tăng giới hạn cache.

Kiểm thử mới: waveform dùng mặc định/keyword/positional và bins vượt giới hạn; thumbnail count vượt giới hạn và keyword/positional; cache RAM và cache đĩa sau khi xóa cache RAM. Với ASR không liên quan, không đổi model. Trong fixture waveform hai yêu cầu tương đương dùng một decode; thumbnail 32 frame chỉ thu thập một lượt cho hai yêu cầu. Không phải benchmark tốc độ thực tế.

Báo cáo: rc955_direct.log (21), rc955_rc910_919.log (51), rc955_regression.log (163, chứa một số bài trùng direct). Chưa nghiệm thu toàn suite, GUI Qt, Windows/DPI, media thực tế, RAM hoặc ASR. Không tuyên bố production.
