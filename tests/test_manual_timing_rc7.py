from pathlib import Path
import pytest
from vnvoice.video_tools import Cue
from vnvoice.timing_precision import shift_cues_bounded
from vnvoice.subtitle_ai import shift_cues

def test_shift_metadata_and_reversibility():
    c=Cue(1000,2000,'中文',123,456,True,'A')
    moved=shift_cues_bounded([c],250,4000)
    assert moved == [Cue(1250,2250,'中文',123,456,True,'A')]
    assert shift_cues_bounded(moved,-250,4000)==[c]
    assert shift_cues([c],100)[0].speaker=='A'

@pytest.mark.parametrize('offset',[-1001,2001])
def test_bounds_rejected(offset):
    c=Cue(1000,2000,'a')
    with pytest.raises(ValueError): shift_cues_bounded([c],offset,4000)
    assert c.start_ms==1000 and c.end_ms==2000

def test_no_automatic_asr_offset():
    source=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
    assert 'video_asr_offset' not in source
    assert "timing_menu.addAction('Dời timecode…', self._video_choose_shift_scope)" in source
    assert "self._video_apply_timing_offset()" in source.split("    def _video_choose_shift_scope(self):")[1].split("    @committed_edit")[0]
    method=source.split('    def _video_apply_timing_offset(self):')[1].split('    def ')[0]
    assert 'shift_cues_bounded' in method and 'QMessageBox.question' in method
    assert 'setRowCount' not in method
    assert '_video_autosave_session()' in method
