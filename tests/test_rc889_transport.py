from types import SimpleNamespace as NS
from unittest.mock import Mock
from test_rc879_workspace_state import method
import pytest

@pytest.mark.parametrize('active,playing,ready,mode',[(False,False,False,0),(False,False,True,0),(True,False,True,0),(True,True,True,1),(True,True,True,2)])
def test_transport(active,playing,ready,mode):
    player=Mock(); player.source().isEmpty.return_value=not active
    player.PlaybackState.PlayingState=1; player.playbackState.return_value=int(playing)
    o=NS(_preview_player=player,_preview_path='a' if active else '',preview_play=Mock(),preview_seek=Mock(),preview_full=Mock(),preview_mute=Mock(),preview_volume=Mock(),preview_mode=Mock(),clips=Mock(),audio=Mock(),last_preview='',_sample_revision=None,_revision=0)
    o.preview_mode.currentIndex.return_value=mode; o.clips.count.return_value=int(ready); o.audio.count.return_value=int(ready)
    method('sync_transport',studio_preview_icon=lambda x:x)(o)
    o.preview_play.setIcon.assert_called_once_with('pause' if playing else 'play')
    o.preview_play.setEnabled.assert_called_once_with(active or ready)
    o.preview_seek.setEnabled.assert_called_once_with(active)
    o.preview_full.setEnabled.assert_called_once_with(active and mode!=1)
    o.preview_mute.setEnabled.assert_called_once_with(active and mode!=0)
    o.preview_volume.setEnabled.assert_called_once_with(active and mode!=0)
    o.preview_full.setVisible.assert_called_once_with(mode!=1)
    o.preview_mute.setVisible.assert_called_once_with(mode!=0)
    o.preview_volume.setVisible.assert_called_once_with(mode!=0)

def test_play_without_loaded_source():
    o=NS(_preview_player=None,preview_available=lambda:True,play_selected_source=Mock())
    method('toggle_preview')(o)
    o.play_selected_source.assert_called_once()
