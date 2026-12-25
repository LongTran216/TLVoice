import wave
import struct
import pytest
from vnvoice.narration_quality import screen_chunks, review_narration

def audio(path, runs):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,8000,0,'NONE',''))
        for sample,seconds in runs:
            f.writeframes(struct.pack('<h',sample)*round(seconds*8000))
    return path

@pytest.mark.parametrize('runs,flag', [([(500,1),(0,2),(500,1)],'long_internal_pause'), ([(0,2),(500,1)],'long_edge_pause'), ([(500,1),(0,2)],'long_edge_pause'), ([(500,1),(0,.5),(500,1)],None), ([(0,4)],'near_silence')])
def test_pauses(tmp_path,runs,flag):
    row=screen_chunks(['Xin chào mọi người.'],[audio(tmp_path/'a.wav',runs)])[0]
    assert row['flags']==([flag] if flag else [])

def test_cross_block_pause(tmp_path):
    row=screen_chunks(['Xin chào mọi người.'],[audio(tmp_path/'a.wav',[(500,7),(0,2),(500,1)])])[0]
    assert row['internal_quiet_seconds']==2

def test_selective(tmp_path,monkeypatch):
    path=audio(tmp_path/'a.wav',[(500,1),(0,2),(500,1)])
    calls=[]
    def review(text, paths, **kw):
        calls.extend(paths)
        return {'model':'mock','chunks':[{'chunk':1,'cer':0,'review':False}]}
    monkeypatch.setattr('vnvoice.speech_verification.review_chunks',review)
    result=review_narration(['Xin chào mọi người.'],[path],selective_asr=True)
    assert calls==[path] and result['asr_checked']==1
