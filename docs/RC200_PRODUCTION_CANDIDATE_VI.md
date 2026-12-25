# RC200 – Production Candidate (chưa chứng nhận ổn định)

## Phạm vi
- Dùng chung `worker_entry.py` cho đường khởi động worker lồng tiếng và audiobook. Python nguồn vẫn chạy `-m`; EXE onedir gọi chính EXE với `--vnvoice-worker <kind> <request.json>`.
- Launcher phân luồng trước khi nạp Qt; từ chối loại worker/đường dẫn yêu cầu không hợp lệ. Giữ nhật ký cho EXE windowed khi stdout/stderr không có.
- Bỏ fallback lồng tiếng trực tiếp trong EXE và bỏ chặn tùy chọn tách audiobook; mặc định tách worker. Không thay đổi pipeline render, model, ngưỡng RAM, timecode hoặc kiểm chứng chất lượng.
- Đồng bộ phiên bản 18.0.6rc200 và tên Portable.

## Nghiệm thu
- Kiểm thử launcher bằng Python thật với WAV checkpoint; không cần Qt hoặc model thật. Kiểm tra định tuyến audiobook với tài liệu không tồn tại (thất bại đúng đường worker, không mở GUI).
- Kiểm thử lệnh frozen bằng mô phỏng `sys.frozen`, không phải EXE PyInstaller thật.
- Trên Windows cần đóng gói bằng BUILD_PORTABLE.bat, thử lồng tiếng và audiobook từ EXE, kiểm tra tiến trình con, hủy, checkpoint, thời lượng và chất lượng. Chạy VERIFY_PRODUCTION.bat --output reports\acceptance-rc200 --tests --models --speech <WAV> --model small. Không công nhận ổn định nếu chưa nghiệm thu.

## Tồn đọng
Tự phục hồi lồng tiếng khi đủ RAM, điều phối RAM xuyên tiến trình, quota cache chung, watchdog, CPU theo engine, Proxy VFR, Adaptive Batch ASR, Foreground OCR, DER Sherpa, chất lượng VieNeu/ACE-Step, Adaptive Chunk Planning, khử trùng lặp WAV, cache TTS chung, giao diện Qt và Portable Offline thật vẫn cần hoàn thiện/nghiệm thu. Không kích hoạt tính năng thử nghiệm mới. Không tự động hạ ngưỡng RAM hoặc bỏ kiểm chứng.
