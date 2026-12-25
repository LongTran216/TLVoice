# RC236 – Regression Verified

Mã nguồn không thay đổi so với ZIP Acceptance Verification. Toàn bộ 405 file test được chia 21 nhóm, chạy trên Linux/Python 3.13.5; 4 tiến trình đồng thời, dữ liệu tách biệt, plugin pytest bên ngoài tắt.

- 2509 passed, 0 failed, 0 errors, 7 skipped (gồm một skip khi thu thập module).
- 21/21 nhóm exit 0. JUnit có 2516 mục, gồm 2515 test thu thập và một module skip khi thu thập.
- SHA-256 nguồn theo source_fingerprint: `b17538017ed09adfa31003e028a28b7792e9e219efd2593cd8773999a43c8780`.
- Đối chiếu từng entry ZIP gốc sau kiểm thử: không thay đổi.
- Không thay đổi thuật toán hoặc dependency; không có benchmark AI mới.

## Chưa nghiệm thu
Windows 11/Python 3.11, PySide6/GUI và DPI vật lý, Windows Job Object thật, model TTS/ASR/Sherpa thật, Portable Offline. Không công nhận phát hành hoàn chỉnh.

## Bằng chứng
`rc236_regression_evidence/summary.json`, 21 XML JUnit và log tương ứng.
