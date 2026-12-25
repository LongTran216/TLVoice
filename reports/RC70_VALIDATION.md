# RC70 Validation

## Phạm vi
- Tái thiết kế cửa sổ Nhân vật và giọng nói.
- Tái thiết kế cửa sổ Cảm xúc lời thoại.
- Không thay đổi logic xử lý AI và pipeline lồng tiếng.

## Kiểm tra đã chạy
- `python -m py_compile src/vnvoice/main.py`
- `pytest tests/test_workspace_12322_static.py tests/test_v66_clean_panel_background.py tests/test_v65_clean_workspace.py`

## Ghi chú
- Cần kiểm tra lại trên môi trường Windows 11/PySide6 thật để xác nhận khoảng cách, chiều rộng nút và trải nghiệm thực tế của hai cửa sổ mới.
