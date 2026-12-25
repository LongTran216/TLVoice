from pathlib import Path
import ast
import pytest

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT/'src/vnvoice/main.py').read_text(encoding='utf-8')
RECOVERY = (ROOT/'src/vnvoice/recovery_workspace_dialog.py').read_text(encoding='utf-8')

def test_inspector_has_single_commit_and_context_actions():
    block = MAIN.split('self.video_caption_edit = QPlainTextEdit()',1)[1].split('position_toggle =',1)[0]
    assert block.count('self._video_apply_text') == 1
    assert 'self._video_listen_selected' not in block
    assert 'self._video_regenerate_selected_dub' not in block
    assert "context.addAction('Nghe lời thoại gốc', self._video_listen_selected)" in MAIN
    assert "context.addAction('Tạo lại giọng', self._video_regenerate_selected_dub)" in MAIN

def test_position_wrap_and_scroll():
    block = MAIN.split('xy = QFormLayout()',1)[1].split('self.video_safe_guides.setToolTip',1)[0]
    assert 'QFormLayout.WrapLongRows' in block
    assert "xy.addRow('X', self.video_x)" in block
    assert "xy.addRow('Y', self.video_y)" in block
    assert 'cue_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)' in MAIN
    assert 'fields.setSizeConstraint(QLayout.SetMinimumSize)' in MAIN

def test_recovery_preserves_selection_and_mode_contract():
    ast.parse(RECOVERY)
    for name in ("'fast'", "'balanced'", "'deep'", 'priority_indices(rows)', 'set(range(len(rows)))', 'self.choose(set())'):
        assert name in RECOVERY
    assert 'self.start.setEnabled(bool(indices))' in RECOVERY

def test_recovery_dialog_when_qt_available(monkeypatch):
    monkeypatch.setenv('QT_QPA_PLATFORM','offscreen')
    pytest.importorskip('PySide6')
    from PySide6.QtWidgets import QApplication, QWidget
    from vnvoice.recovery_workspace_dialog import RecoveryWorkspaceDialog
    app = QApplication.instance() or QApplication([])
    parent = QWidget()
    heard = []
    dialog = RecoveryWorkspaceDialog(parent, [(0,1000,'gap'),(2000,3000,'edge')], lambda a,b: heard.append((a,b)))
    dialog.choose({0,1})
    assert dialog.selection() == ([(0,1000),(2000,3000)],'deep')
    assert dialog.exhaustive()
    dialog.listing.setCurrentRow(1)
    dialog.listen_button.click()
    assert heard == [(2000,3000)]
    dialog.choose(set())
    assert not dialog.start.isEnabled()
    dialog.close()
