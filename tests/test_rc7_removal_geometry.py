"""Regression checks for the viewport-based removal layout."""
from pathlib import Path

MAIN = ((Path(__file__).resolve().parents[1] / 'src/vnvoice/main.py').read_text(encoding='utf-8') + (Path(__file__).resolve().parents[1] / 'src/vnvoice/main_widgets.py').read_text(encoding='utf-8'))

def test_removal_has_own_viewport():
    assert "('Biên tập video', self._scroll_workspace(build_page('Video editor', self._video_tab)))" in MAIN
    assert 'if i in (5, 8):\n                    self.pages.addWidget(page)' in MAIN

def test_canvas_budget_excludes_controls():
    panel = MAIN.split('class _RemovalPreviewPanel(QWidget):')[1].split('class _RemovalStatusLabel')[0]
    assert 'self.height() - margins.top() - margins.bottom() - reserved' in panel
    assert 'preview.heightForWidth(width)' in panel
    assert 'min(available, target)' in panel
    assert 'def minimumSizeHint(self)' in panel

def test_timeline_is_adjacent_to_canvas():
    tab = MAIN.split('    def _subtitle_removal_tab(self):')[1].split('    def _subtitle_format_time',1)[0]
    assert tab.index('pv.addWidget(self.remove_preview, 0)') < tab.index('pv.addLayout(timeline)') < tab.index('pv.addStretch(1)')
    assert 'self.remove_status=_RemovalStatusLabel(' in tab
