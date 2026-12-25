import wave
import numpy as np
import pytest
from threading import Event
from types import SimpleNamespace as S
from vnvoice.video_tools import Cue
from vnvoice.timecode_intelligence import trim_digital_tails, select_ctc_regions
from vnvoice.subtitle_ai import clean_transcription_segments, refine_cues_with_audio
from vnvoice.ctc_alignment import refine_ctc


def wav(tmp_path, tail=0):
    p=tmp_path/'speech.wav'
    x=np.zeros(32000,dtype='<i2'); x[8000:16000]=np.resize(np.array([3000,-3000],dtype=np.int16),len(x[8000:16000]))
    x[16000:19200]=tail
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    return p


def test_two_edges(tmp_path):
    c=Cue(250,1400,'你好',speaker='A')
    r=refine_cues_with_audio([c],wav(tmp_path),'precise')[0]
    assert 480<=r.start_ms<=520 and r.end_ms==1040
    assert r.speaker==c.speaker and r.text==c.text


def test_nonzero_tail(tmp_path):
    c=Cue(500,1400,'你好')
    r=trim_digital_tails([c],wav(tmp_path,1))[0]
    assert r.end_ms==1240


def test_all_silence(tmp_path):
    c=Cue(1500,1900,'你好')
    assert trim_digital_tails([c],wav(tmp_path))==[c]


def test_cancel(tmp_path):
    e=Event();e.set()
    with pytest.raises(InterruptedError): trim_digital_tails([Cue(0,1000,'a')],wav(tmp_path),cancel=e)


def test_ctc_budget():
    before=[Cue(i*2000,i*2000+1500,'你好') for i in range(40)]
    after=[Cue(c.start_ms+100,c.end_ms,'你好') for c in before]
    selected,deferred=select_ctc_regions(before,after)
    assert len(selected)==8 and deferred==32
    assert select_ctc_regions(before,before)==(set(),0)


def test_vad_disagreement():
    c=Cue(500,1000,'你好')
    assert select_ctc_regions([c],[c],[(700*16,1000*16)])[0]=={0}


def test_selective_ctc(tmp_path):
    calls=[]
    cues=[Cue(200,600,'你'),Cue(800,1300,'好')]
    def align(pcm,text):
        calls.append(text);return None
    assert refine_ctc(cues,wav(tmp_path),align,selected={1})==cues
    assert calls==['好']


def test_nested_dialogue_preserved():
    out=clean_transcription_segments([S(start=0,end=2,text='甲'),S(start=.5,end=1,text='乙')])
    assert out==[Cue(0,2000,'甲\n乙')]
