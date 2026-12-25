import pytest
from unittest.mock import Mock
from types import SimpleNamespace as NS
from vnvoice.composer_timeline import boundaries, locate, cursor
from test_rc879_workspace_state import method

def test_boundaries_and_clicks():
    e=boundaries([{'seconds':2.5},{'seconds':7.5}]); assert e==(0,2.5,10)
    assert [locate(e,x) for x in (0,2.49,2.5,9.99,10,-1)]==[0,0,1,1,None,None]
@pytest.mark.parametrize('bad',[0,-1,float('nan'),float('inf')])
def test_invalid_duration(bad):
    with pytest.raises(ValueError): boundaries([{'seconds':bad}])
def test_cursor():
    e=(0,2,10); assert cursor(e,('a','b'),'b',3000)==5
    assert cursor(e,('a','b'),'a',5000)==2
    assert cursor(e,('a','a'),'a',500)==None
    assert cursor(e,('a','b'),'c',500)==None
@pytest.mark.parametrize('mode,video,audio,sample,expected',[(0,1,1,False,'video'),(1,1,1,False,'audio'),(2,1,1,True,'sample'),(2,1,1,False,'video'),(0,0,1,False,'audio'),(1,1,0,False,'video'),(0,0,0,False,None)])
def test_play_source_without_timeline(mode,video,audio,sample,expected):
    o=NS(preview_mode=Mock(),clips=Mock(),audio=Mock(),open_clip=Mock(),listen_audio=Mock(),play_sample=Mock(),sample_is_current=lambda:sample)
    o.preview_mode.currentIndex.return_value=mode; o.clips.count.return_value=video; o.audio.count.return_value=audio
    method('play_selected_source')(o)
    assert o.open_clip.call_count==int(expected=='video')
    assert o.listen_audio.call_count==int(expected=='audio')
    assert o.play_sample.call_count==int(expected=='sample')
