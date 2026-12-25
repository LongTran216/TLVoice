from pathlib import Path
import ast

MAIN=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
VIDEO=MAIN.split('    def _video_tab(self):',1)[1].split('    def _video_listen_selected',1)[0]

def test_workspace_navigation_has_real_editor_page():
    ast.parse(MAIN)
    assert 'self._video_workspace_layout = editor_layout' in VIDEO
    assert 'editor_layout.addWidget(split, 1)' in VIDEO
    assert 'editor_layout.addWidget(self.pro_timeline)' in VIDEO
    assert 'workspace_tabs.hide()' in VIDEO
    assert 'layout.addWidget(editor_surface, 1)' in VIDEO

def test_audio_compact_top_alignment():
    assert '_WorkspaceColumns(audio_basic, dub_group, compact=True)' in VIDEO
    assert 'audio_basic_layout.setAlignment(Qt.AlignTop)' in VIDEO
    assert 'dub_group_layout.setAlignment(Qt.AlignTop)' in VIDEO
    assert "voice_form.addRow('Giọng đọc', self.video_dub_voice)" in VIDEO
    assert "voice_form.addRow('Tốc độ', self.video_dub_rate)" in VIDEO

def test_source_full_width_and_subtitle_order():
    assert "self.source_toggle.setText('Nguồn video')" in VIDEO
    assert 'project_bar.addWidget(self.source_toggle, 1)' in VIDEO
    assert VIDEO.index('subtitle_layout.addWidget(self._subtitle_columns)') < VIDEO.index('subtitle_layout.addWidget(subtitle_basic)')
    assert 'fields.addWidget(position_toggle); fields.addWidget(position_panel)' in VIDEO
    assert 'subtitle_layout.addWidget(position_toggle)' not in VIDEO
    assert 'position_toggle.setChecked(False)' in VIDEO
    assert "xy.addRow('X', self.video_x)" in VIDEO
    assert "xy.addRow('Y', self.video_y)" in VIDEO
    assert 'xy.setRowWrapPolicy(QFormLayout.WrapLongRows)' in VIDEO

def test_audio_disclosure_does_not_hide_editor():
    node=next(n for n in ast.walk(ast.parse(MAIN)) if isinstance(n,ast.FunctionDef) and n.name=='toggle_design')
    code=ast.get_source_segment(MAIN,node)
    assert 'opts.setVisible(opened)' in code
    assert 'editor_surface' not in code
    assert 'audio_panel_open' in code
