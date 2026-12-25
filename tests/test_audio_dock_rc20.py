from pathlib import Path
import ast

ROOT=Path(__file__).resolve().parents[1]
CODE=((ROOT/'src/vnvoice/main.py').read_text(encoding='utf-8') + (ROOT/'src/vnvoice/main_widgets.py').read_text(encoding='utf-8'))

def test_dock_has_no_incompatible_height_cap():
    assert 'self.player_panel.setMaximumHeight' not in CODE
    assert 'self.progress_bar.setMaximumHeight' not in CODE
    panel=CODE.split('class AudioPreview(QWidget):')[1].split('class Waveform')[0]
    assert 'QSizePolicy.Minimum' in panel
    assert 'outer.setSpacing(4)' in panel
    assert '_RemovalStatusLabel' in panel

def test_no_global_button_graphics_effects():
    assert '[ButtonMotion(b)' not in CODE
    assert 'padding-top: 11px; padding-bottom: 9px' not in CODE

def test_section_controls_can_grow():
    for name in ('player_toggle','source_toggle','video_speaker_toggle'):
        assert f'{name}.setFixedHeight' not in CODE
    assert 'options_toggle.setFixedHeight' not in CODE
    assert 'from .studio_checkbox import' in CODE
    checkbox=(ROOT/'src/vnvoice/studio_checkbox.py').read_text(encoding='utf-8')
    assert 'max(29, fm.height()+8)' in checkbox

def test_editor_toolbar_owns_edit_commands():
    ast.parse(CODE)
    part=CODE.split('def _video_tab(self):',1)[1].split('def _video_listen_selected',1)[0]
    assert 'timeline_tools = self.pro_timeline.command_bar' in part
    assert 'timeline_tools.insertWidget(0, commands)' in part
    assert "edit_menu.addAction('Xuất phụ đề…', self._video_export_subtitles)" in part
    assert 'export_sub = QToolButton' not in part
    assert 'canvas.customContextMenuRequested.connect(cue_context)' in part
    assert 'fields.addWidget(save_cue)' in part
    assert 'save_cue.clicked.connect(self._video_apply_text)' in part
    assert 'actions.addWidget(btn, action_index//2, action_index%2)' not in part

def test_workspace_verifier_checks_dock_geometry():
    code=(ROOT/'scripts/verify_workspace.py').read_text(encoding='utf-8')
    ast.parse(code)
    assert "'audio_dock':True" in code
    assert 'dock.rect().contains(rect)' in code
    assert 'a.intersects(b)' in code
