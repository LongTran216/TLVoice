from pathlib import Path
from vnvoice.startup_scope_audit import unresolved_globals
from vnvoice.quality_center import recent, record, execution_report


def test_main_scope():
    path = Path(__file__).resolve().parents[1] / 'src/vnvoice/main.py'
    assert unresolved_globals(path.read_text(encoding='utf-8')) == []


def test_cross_method_scope_regression():
    source = '''class MainWindow:
    def video(self):
        def panel_open(): return True
        return panel_open()
    def ai(self):
        return panel_open()
'''
    assert unresolved_globals(source) == [('module.MainWindow.ai', 5, 'panel_open')]


def test_nested_callback_scope():
    source = '''import os
class Main:
    def page(self):
        value = 1
        def callback(): return value + missing + len(os.name)
        return callback
'''
    assert unresolved_globals(source) == [('module.Main.page.callback', 5, 'missing')]


def test_execution_reports_filter_before_limit(tmp_path):
    execution_report(tmp_path, 'old execution', 'completed', elapsed=5)
    for i in range(4):
        record(tmp_path, 'quality', None)
    assert recent(tmp_path, limit=1)[0]['task'] == 'quality'
    assert recent(tmp_path, limit=1, scope_prefix='execution only')[0]['task'] == 'old execution'
    assert recent(tmp_path, limit=1, scope_prefix='execution only', status='failed') == []
