from pathlib import Path
import pytest
from vnvoice.workspace_core import find_dialogue_row, vertical_video_workspace, speaker_track_color

ROOT = Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('query,current,expected', [('xin chao',-1,0),('XIN CHÀO',0,2),('xin chao',2,0),('#2',-1,1),('#0',0,None),('#4',0,None),('không có',1,None),('',1,None),('朋友',-1,1)])
def test_find_preserves_row_order(query,current,expected):
    assert find_dialogue_row(['Xin chào','朋友','Xin chào bạn'],query,current)==expected

def test_splitter_hysteresis():
    assert vertical_video_workspace(900)
    assert not vertical_video_workspace(1400,True)
    assert vertical_video_workspace(1120,True)
    assert not vertical_video_workspace(1120,False)

def test_role_color_is_stable_and_neutral_for_unknown():
    assert speaker_track_color('Chưa xác định') == speaker_track_color('')
    assert speaker_track_color('Speaker 1') == speaker_track_color('Speaker 1')
    assert speaker_track_color('Speaker 1').startswith('#')
    assert speaker_track_color('Speaker 1') != speaker_track_color('')

def test_workspace_wiring():
    source=(ROOT/'src/vnvoice/main.py').read_text(encoding='utf-8')
    assert "(self.video_browser_toggle, editor, 'rc100_browser_open', True)" in source
    assert 'self.pro_timeline.canvas.select.connect(self._video_context_cue_selected)' in source
    assert 'self.pro_timeline.inspect_cue.connect(self._video_focus_inspector)' in source
    assert 'layout.addWidget(editor)' in source
    assert 'player = CueAudition(dialog, source)' in source
    assert 'split.setOrientation(orientation)' in source
    assert source.count('self.video_cues = QTableWidget(0, 5)') == 1
    assert 'self._show_video_workspace(i)' in source
    assert 'editor_surface.setVisible(True)' in source
