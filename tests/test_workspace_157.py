from pathlib import Path
import ast
S=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text(encoding="utf-8")
def test_syntax(): ast.parse(S)
def test_overflow_accessible(): assert 'scroller.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)' in S
def test_dock_flexible():
    assert 'self.stop_task.setFixedWidth' not in S
    assert 'self.preview_result.setFixedWidth' not in S
    assert 'self.queue_label.setMinimumWidth(0)' in S
def test_progress_readable():
    assert 'self.progress_bar.setMinimumHeight(22)' in S
    assert "self.progress_bar.setFormat('%p%')" in S
def test_tab_overflow(): assert 'tabs.setUsesScrollButtons(True)' in S
