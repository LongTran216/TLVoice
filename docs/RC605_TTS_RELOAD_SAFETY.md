# RC605 – TTS Reload Safety

- Nạp lại SDK phải kiểm tra ngưỡng RAM 2 GiB sau khi giải phóng model cũ.
- Dùng chung phạm vi điều phối khi synthesize gọi nạp model, không vào khóa lồng nhau.
- Giữ FP32, không tự kích hoạt INT8. Cache thử nghiệm không đổi.
- Cấu hình CPU RC604 được ràng buộc hash engine.py nên cần benchmark lại sau cập nhật.
- Kiểm thử giả lập: 169 đạt, chưa benchmark model thật hoặc Windows GUI.
