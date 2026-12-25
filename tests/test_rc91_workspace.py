from pathlib import Path
import ast
import pytest
from vnvoice.compact_layout import pack_cells

ROOT = Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('width', [320, 480, 768, 1024, 1200, 1920])
def test_compact_fields_wrap_without_stretch(width):
    sizes = [(260, 55), (100, 55), (360, 55), (100, 55), (100, 55), (110, 55), (180, 30)]
    boxes, height = pack_cells(sizes, width, 12, 7)
    for i, (x,y,w,h) in enumerate(boxes):
        assert 0 <= x and x+w <= width and y+h <= height
        assert w == min(width, sizes[i][0])
        for ox,oy,ow,oh in boxes[:i]:
            assert x>=ox+ow or ox>=x+w or y>=oy+oh or oy>=y+h
    if width>=480:
        assert boxes[0][1] == boxes[1][1]
    if width>=1200:
        assert height<=117


def test_hidden_cell_and_empty_layout():
    assert pack_cells([], 500)==([],0)
    a,h=pack_cells([(100,40),(100,40)], 210, 10, 5)
    assert a==[(0,0,100,40),(110,0,100,40)] and h==40
    a,h=pack_cells([(100,40),(100,40)], 209, 10, 5)
    assert a[1]==(0,45,100,40) and h==85


def test_timeline_toggle_preserves_instance_and_refreshes():
    source=(ROOT/'src/vnvoice/main.py').read_text(encoding='utf-8')
    ast.parse(source)
    assert source.count('self.pro_timeline=ProTimeline()')==1
    assert 'self.timeline_toggle.toggled.connect(toggle_timeline)' in source
    assert 'panel_bar.insertWidget(0, self.timeline_toggle)' in source
    assert 'editor_layout.addLayout(panel_bar)' in source
    assert 'editor_layout.addWidget(self.pro_timeline)' in source
    assert "panel_open('timeline_panel_open', True)" in source
    assert "setValue('timeline_panel_open', opened)" in source
    assert 'self.pro_timeline.setVisible(opened)' in source
    assert "if not getattr(self, '_timeline_panel_open', True): return" in source
    assert 'if opened and hasattr(self, \'_timeline_timer\'):' in source
    assert 'typography_layout = QFormLayout(typography)' in source
    assert 'from .compact_flow import CompactFlow' not in source
    assert 'self.video_karaoke.toggled.connect(refresh_effect_rows)' in source


def test_full_mainwindow_startup_when_qt_available(monkeypatch):
    import os, sys, subprocess, importlib.util
    if importlib.util.find_spec('PySide6') is None:
        pytest.skip('PySide6 unavailable: full window startup is NOT verified')
    for safe in ('0', '1'):
        subprocess.run([sys.executable, str(ROOT/'scripts/verify_gui_startup.py')],
                       env={**os.environ, 'QT_QPA_PLATFORM':'offscreen', 'VNVOICE_SAFE_START':safe},
                       check=True, timeout=180)
