from vnvoice.music_options import estimate_duration, production_options, summary, PRESETS
from vnvoice.music_long import plan
import pytest

def test_lyrics_and_bpm():
    text='[Verse]\n'+'một hai ba bốn '*50
    assert estimate_duration(True,text,80)['seconds']>estimate_duration(True,'một hai',80)['seconds']
    assert estimate_duration(True,text,80)['seconds']>estimate_duration(True,text,160)['seconds']
    assert estimate_duration(True,text,80,structure='short')['seconds']<=estimate_duration(True,text,80,structure='extended')['seconds']

def test_cjk_and_tags():
    assert estimate_duration(True,'[Verse]\n你好世界',90)['units']==4

def test_long_unbounded():
    assert estimate_duration(True,'từ '*10000,90)['seconds']>180
    assert summary(2147483647,30,2)['segments']>1000000

@pytest.mark.parametrize('duration',[15,30,31,60,61,180,181,3600])
def test_summary_matches_plan(duration):
    lengths=plan(duration,60,2)
    assert summary(duration,60,2)['segments']==len(lengths)
    assert summary(duration,60,2)['longest']==max(lengths)

def test_options():
    assert production_options('auto',5,300)['segment_limit']==30
    assert production_options('auto',10,300)['segment_limit']==60
    assert production_options('detail',10,30)['steps']==12
    assert not production_options('safe',3,30)['low_memory']
    assert production_options('manual',3,30) is None

def test_presets():
    for preset in PRESETS:
        assert estimate_duration(False,'',90,preset)['seconds']>=15
