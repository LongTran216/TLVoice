from pathlib import Path
import ast
SOURCE=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
VIDEO=SOURCE.split('    def _video_tab(self):',1)[1].split('    def _video_listen_selected',1)[0]

def test_rc94_browser_restored():
    ast.parse(SOURCE)
    assert "'rc100_browser_open', True" in VIDEO
    assert "split.insertWidget(0, editor)" in VIDEO
    assert 'self._restore_video_split_sizes([380, 650, 300])' in VIDEO
    assert 'self._video_editor_split.setSizes(sizes)' in VIDEO
    assert VIDEO.count('self.video_cues = QTableWidget(0, 5)') == 1

def test_focus_and_reset_are_wired():
    assert 'focus_button.toggled.connect(focus_preview)' in VIDEO
    assert 'reset_button.clicked.connect(reset_workspace)' in VIDEO
    assert 'self._rc100_panel_snapshot = tuple' in VIDEO
    assert VIDEO.count("not getattr(self, '_rc100_switching_focus', False)") == 2
    assert 'layout.insertLayout(layout.indexOf(split), panel_bar)' in VIDEO

def test_direct_browser_commands():
    for name in ('_video_add_cue','_video_delete_cue','_video_find_cue'):
        assert 'self.'+name in VIDEO.split('browser_actions = QHBoxLayout()',1)[1].split('preview = QWidget()',1)[0]
