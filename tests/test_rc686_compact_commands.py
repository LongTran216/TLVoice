from pathlib import Path
import ast
import pytest
from vnvoice.compact_commands import command_columns, command_height

SOURCE = Path(__file__).resolve().parents[1]/'src/vnvoice/main.py'
TEXT = SOURCE.read_text(encoding='utf-8')

def test_wide_and_narrow_reflow():
    assert [command_columns(w,100,5,5) for w in (600,520,420,315,210,100)] == [5,5,3,3,2,1]
    assert command_height(5,3,28,5) == 61
    assert command_height(5,1,28,5) == 160
    assert command_height(0,1,28) == 0

def test_geometry_fits_available_width_and_uses_all_buttons():
    for count in range(1,12):
        for width in range(100,1400,7):
            cols=command_columns(width,100,count)
            assert 1<=cols<=count
            assert cols*100+(cols-1)*5<=width
            assert command_height(count,cols,28)>=28

def test_task_commands_unique_and_direct():
    part=TEXT.split('    def _tasks_tab(self):',1)[1].split('    def _video_auto_summary_text',1)[0]
    assert part.count('clicked.connect(self._refresh_tasks)')==1
    for name in ('_create_media_batch','_resume_media_batch','_inspect_media_batch'):
        assert part.count('self.'+name+')')==1
    assert 'layout.addWidget(_CompactCommandBar(batch, refresh))' in part
    assert 'setColumnStretch' not in part
    assert 'request_cancel' not in part
    assert TEXT.count('self.stop_task.clicked.connect(self.request_cancel)')==1
    assert 'self.stop_task.setEnabled(active and not cancelling)' in TEXT
    assert 'root.addWidget(self.player_dock)' in TEXT

def test_role_commands_and_distinct_lock_actions_retained():
    part=TEXT.split('        auto_cast_btn =',1)[1].split('        role_table =',1)[0]
    for name in ('_video_auto_bind_pro','_video_review_roles','_video_preview_role_source','_video_preview_cast_pro','_video_next_role_cue','_video_director_pro','_video_restore_pro'):
        assert part.count('self.'+name+')')==1
    assert '_video_edit_speaker_locks(True)' in part and '_video_edit_speaker_locks(False)' in part
    assert part.count('_CompactCommandBar(')==1

def test_qt_geometry_when_available(monkeypatch):
    monkeypatch.setenv('QT_QPA_PLATFORM','offscreen')
    pytest.importorskip('PySide6')
    from PySide6.QtWidgets import QApplication, QWidget, QGridLayout, QLayout, QPushButton, QSizePolicy
    from PySide6.QtCore import Qt, QSize, QEvent, QTimer
    app=QApplication.instance() or QApplication([])
    node=next(n for n in ast.parse(TEXT).body if isinstance(n,ast.ClassDef) and n.name=='_CompactCommandBar')
    # Compile the exact production class, without importing models.
    node=ast.fix_missing_locations(node)
    for n in ast.walk(node):
        if isinstance(n,ast.ImportFrom) and n.module=='compact_commands':
            n.module='vnvoice.compact_commands'; n.level=0
    env=locals().copy()
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(SOURCE),'exec'),env)
    buttons=[QPushButton(t) for t in ('Dừng tác vụ','Làm mới','Thêm batch','Tiếp tục batch','Chi tiết batch')]
    bar=env['_CompactCommandBar'](*buttons)
    for width in (850,360,180,850):
        bar.resize(width,bar.heightForWidth(width))
        bar.show(); app.processEvents()
        assert len({(b.width(),b.height()) for b in buttons})==1
        for i,a in enumerate(buttons):
            assert bar.rect().contains(a.geometry())
            assert all(not a.geometry().intersects(b.geometry()) for b in buttons[i+1:])
    bar.close()
