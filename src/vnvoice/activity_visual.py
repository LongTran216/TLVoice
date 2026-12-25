"""Semantic status colors independent of global/custom theme; no animation."""
ACTIVITY_STATES = {
    'ready': ('●  SẴN SÀNG', 'Có thể bắt đầu tác vụ.', '#d1fae5', '#134e3c', '#379b76'),
    'running': ('◌  ĐANG XỬ LÝ', 'Tác vụ đang hoạt động.', '#dbeafe', '#1e3a65', '#60a5fa'),
    'waiting': ('◌  CHỜ TÀI NGUYÊN', 'Đang chờ quyền sử dụng model.', '#fef3c7', '#573b12', '#d4a44c'),
    'cancelling': ('◌  ĐANG HỦY', 'Đã yêu cầu dừng tại điểm an toàn.', '#ffedd5', '#663714', '#fb923c'),
    'ram_pause': ('●  TẠM DỪNG · RAM', 'Thiếu RAM; kiểm tra checkpoint trước khi tiếp tục.', '#fef3c7', '#573b12', '#d4a44c'),
    'stopped': ('●  ĐÃ DỪNG', 'Tác vụ đã dừng.', '#e2e8f0', '#374151', '#94a3b8'),
    'completed': ('✓  HOÀN THÀNH', 'Tác vụ và bước cập nhật kết quả đã hoàn tất.', '#d1fae5', '#14532d', '#4ade80'),
    'paused': ('●  TẠM DỪNG', 'Kiểm tra checkpoint và chạy tiếp.', '#fef3c7', '#573b12', '#d4a44c'),
    'incomplete': ('!  CHƯA HOÀN THÀNH', 'Còn dữ liệu chưa xử lý.', '#ffedd5', '#663714', '#fb923c'),
    'needs_review': ('●  CẦN DUYỆT', 'Đã phân tích; chưa xác nhận chất lượng.', '#dbeafe', '#1e3a65', '#60a5fa'),
    'failed': ('!  LỖI · THỬ LẠI', 'Kiểm tra thông báo lỗi trước khi chạy lại.', '#fee2e2', '#681f2c', '#f87171'),
}

def activity_style(state):
    _, _, ink, bg, border = ACTIVITY_STATES[state]
    return (f'QLabel#statePill {{ color:{ink}; background:{bg}; border:1px solid {border}; '
            'border-radius:10px; padding:5px 10px; font-weight:700; }')
