from vnvoice.subtitle_ai import translate_cues, _online_translate, offline_language_status
from vnvoice.video_tools import Cue
import pytest

def test_identity_keeps_cues():
    result=translate_cues([Cue(1,100,'Hello',10,20)], 'en','en')
    assert (result[0].text,result[0].x,result[0].y)==('Hello',10,20)

def test_online_requires_https():
    with pytest.raises(ValueError):
        _online_translate('hello','en','vi','http://example.com/translate')

def test_invalid_mode():
    with pytest.raises(ValueError):
        translate_cues([Cue(1,100,'Hi')], 'en','vi','unknown')
