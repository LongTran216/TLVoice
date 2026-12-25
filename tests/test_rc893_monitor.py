from types import SimpleNamespace as NS
from unittest.mock import Mock
from test_rc879_workspace_state import method
import pytest

@pytest.mark.parametrize('mode,mute,expected',[(0,False,True),(0,True,True),(1,False,False),(1,True,True),(2,False,False),(2,True,True)])
def test_monitor_audio(mode,mute,expected):
    o=NS(preview_mode=Mock(),preview_mute=Mock(),preview_volume=Mock(),_preview_audio=Mock())
    o.preview_mode.currentIndex.return_value=mode
    o.preview_mute.isChecked.return_value=mute
    o.preview_volume.value.return_value=65
    method('apply_monitor_audio',studio_preview_icon=lambda x:x)(o)
    o._preview_audio.setVolume.assert_called_once_with(.65)
    o._preview_audio.setMuted.assert_called_once_with(expected)
    o.preview_mute.setIcon.assert_called_once_with('muted' if expected else 'volume')

def test_composer_omits_playback_rate_controls():
    from test_rc879_workspace_state import SRC
    code=SRC.read_text()
    assert 'preview_rate' not in code and 'apply_monitor_rate' not in code

def test_no_player():
    o=NS(preview_mode=Mock(),preview_mute=Mock(),preview_volume=Mock(),_preview_audio=None)
    o.preview_mode.currentIndex.return_value=0
    method('apply_monitor_audio',studio_preview_icon=lambda x:x)(o)
    o.preview_mute.setIcon.assert_called_once_with('muted')
