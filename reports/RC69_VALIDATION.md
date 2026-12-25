# RC69 Validation

## Phạm vi
- Tái bố cục giao diện tab Âm thanh, Phụ đề và Xuất file trong khu vực biên tập video.
- Không thay đổi engine AI, pipeline lồng tiếng hay logic xuất video.

## Kiểm tra đã chạy
- `python -m py_compile src/vnvoice/main.py`
- `pytest tests/test_workspace_12322_static.py tests/test_v66_clean_panel_background.py tests/test_v65_clean_workspace.py`

## Ghi chú
- Môi trường hiện tại không có PySide6 GUI để nghiệm thu trực quan trên Windows 11.
- Cần kiểm tra lại bằng giao diện thật: độ co giãn theo DPI, cân bằng kích thước 3 tab, và chiều cao các nhóm trong tab Phụ đề và Âm thanh.
