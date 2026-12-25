from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
from vnvoice.long_video_composer import _snapshot, _verify_snapshot
from test_rc879_workspace_state import method, SRC

@pytest.mark.parametrize('exists,revision,expected',[(True,4,True),(False,4,False),(True,3,False)])
def test_sample_availability(tmp_path,exists,revision,expected):
    path=tmp_path/'sample.mp4'
    if exists: path.touch()
    obj=NS(last_preview=str(path),_sample_revision=revision,_sample_identity=_snapshot([path]) if exists else None,_revision=4)
    assert method('sample_is_current',Path=Path,_verify_snapshot=_verify_snapshot)(obj)==expected

@pytest.mark.parametrize('exists,revision,expected',[(True,4,True),(False,4,False),(True,3,False)])
def test_sample_launch(tmp_path,exists,revision,expected):
    path=tmp_path/'sample.mp4'
    if exists: path.touch()
    obj=NS(last_preview=str(path),_sample_revision=revision,_sample_identity=_snapshot([path]) if exists else None,_revision=4,preview_mode=Mock(),start_preview=Mock(),status=Mock())
    obj.sample_is_current=lambda:method('sample_is_current',Path=Path,_verify_snapshot=_verify_snapshot)(obj)
    method('play_sample',Path=Path)(obj)
    assert obj.start_preview.call_count==int(expected)
    assert obj.status.setText.call_count==int(not expected)

def test_compact_layout_wiring():
    code=SRC.read_text()
    assert "basic.addRow('Preset',profile_row)" in code
    assert 'profile_tabs' not in code
    assert 'inspect_box=QGroupBox' not in code
    assert 'root.addWidget(self.status)' in code
    assert "self.sample_button=button('Xem thử 20 giây',self.play_or_create_sample,row)" in code
    assert "self.result_button=button('Mở MP4',self.open_result,row)" in code
    assert 'self.result_button.hide()' in code
