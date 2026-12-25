from pathlib import Path
import ast

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT/'src/vnvoice/main.py').read_text(encoding='utf-8')
VIDEO = MAIN.split('    def _video_tab(self):',1)[1].split('    def _video_listen_selected',1)[0]
TIMELINE = (ROOT/'src/vnvoice/pro_timeline.py').read_text(encoding='utf-8')


def test_single_timeline_command_bar_and_preserved_operations():
    ast.parse(MAIN); ast.parse(TIMELINE)
    assert 'timeline_tools = self.pro_timeline.command_bar' in VIDEO
    assert 'insertLayout(0, timeline_tools)' not in VIDEO
    for callback in ('_video_add_cue', '_video_delete_cue', '_video_focus_inspector'):
        assert f', self.{callback})' in VIDEO
    assert 'find_shortcut.activated.connect(self._video_find_cue)' in VIDEO
    assert 'edit_menu.addMenu(menu)' in VIDEO
    assert "edit_menu.addAction('Xuất phụ đề…', self._video_export_subtitles)" in VIDEO
    assert 'snap.toggled.connect' in TIMELINE and 'lock.toggled.connect' in TIMELINE
    assert 'layout.addWidget(self.scroll)' in TIMELINE
    assert 'self.scroll.valueChanged.connect(self.pan)' in TIMELINE
    assert 'self.scroll.setVisible(c.zoom > 1)' in TIMELINE


def test_workspace_navigation_keeps_existing_pages_and_visibility_controller():
    assert 'workspace_tabs.hide()' in VIDEO
    assert 'layout.addWidget(options_toggle)' in VIDEO
    assert 'options_toggle.toggled.connect(toggle_design)' in VIDEO
    assert 'layout.addWidget(opts)' in VIDEO
    assert "workspace_page('Âm thanh')" in VIDEO
    assert "inspector_tabs.addTab(subtitle_scroll, 'Kiểu chữ')" in VIDEO
    assert VIDEO.count('self.video_cues = QTableWidget(0, 5)') == 1


def test_preview_has_one_style_and_no_duplicate_status_row():
    assert VIDEO.count('controls.setStyleSheet(') == 1
    assert VIDEO.count('floating.addWidget(self.video_preview_state)') == 1
    assert 'bar.addWidget(self.video_preview_state' not in VIDEO
    assert 'right.addWidget(self.video_preview_state)' not in VIDEO
    assert 'videoExportPrimary' in VIDEO
    assert 'VIDEO STUDIO PRO' not in VIDEO
