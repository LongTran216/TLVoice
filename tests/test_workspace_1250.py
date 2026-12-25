from vnvoice.workspace_core import normalize_query, rank_workspaces, fit_rect_to_screen

def test_accented_search():
    assert normalize_query('Phụ Đề') == 'phu de'
    assert rank_workspaces([(0, 'Tạo giọng'), (1, 'Phụ đề'), (2, 'Video')], 'subtitle') == [(1, 'Phụ đề')]

def test_blank_search_and_order():
    assert rank_workspaces([(4, 'Video'), (2, 'Tạo giọng')], '') == [(4, 'Video'), (2, 'Tạo giọng')]

def test_geometry_after_monitor_disconnect():
    assert fit_rect_to_screen((3500, 1000, 1520, 920), (0, 0, 1920, 1080)) == (400, 160, 1520, 920)

def test_geometry_small_screen():
    assert fit_rect_to_screen((-100, -100, 2000, 1200), (0, 0, 1024, 768)) == (0, 0, 1024, 768)
