"""Static regression checks for removal workspace layout."""
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / 'src' / 'vnvoice' / 'main.py'

def test_preview_top_aligned():
    code = SOURCE.read_text(encoding='utf-8') + SOURCE.with_name('main_widgets.py').read_text(encoding='utf-8')
    assert 'pv.addWidget(self.remove_preview, 0)' in code
    assert 'pv.addStretch(1)' in code

def test_aspect_ratio_preview_and_splitter():
    code = SOURCE.read_text(encoding='utf-8') + SOURCE.with_name('main_widgets.py').read_text(encoding='utf-8')
    assert 'class _RemovalPreviewPanel(QWidget)' in code
    assert 'preview.update()' in code
    assert 'main.setChildrenCollapsible(False)' in code

def test_refresh_after_frame():
    code = SOURCE.read_text(encoding='utf-8') + SOURCE.with_name('main_widgets.py').read_text(encoding='utf-8')
    assert 'self.remove_preview.parentWidget().adjust_preview()' in code
