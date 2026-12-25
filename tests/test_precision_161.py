from types import SimpleNamespace as S
from vnvoice.precision_asr import split_word_segments
from vnvoice.speaker_diarization import SpeakerTurn, assign_speakers
from vnvoice.video_tools import Cue, write_ass, read_subtitles
import vnvoice.speaker_diarization as d
import pytest

def test_gap():
    words=[S(start=0,end=.4,word='你好'),S(start=8,end=8.5,word='世界')]
    result=list(split_word_segments([S(start=0,end=9,text='你好世界',words=words)]))
    assert [(x.start,x.end,x.text) for x in result]==[(0,.4,'你好'),(8,8.5,'世界')]

def test_ambiguous():
    assert assign_speakers([Cue(0,2000,'a')],[SpeakerTurn(0,1000,'A'),SpeakerTurn(1000,2000,'B')])==['Chưa rõ']

def test_ass(tmp_path):
    p=tmp_path/'a.ass'; write_ass([Cue(0,1000,'你好',speaker='Nhân vật 1')],p)
    assert read_subtitles(p)[0].speaker=='Nhân vật 1'

def test_retired_backend_no_fallback(monkeypatch):
    monkeypatch.setattr(d,'_diarize_once',lambda *a,**k: pytest.fail('unexpected worker'))
    for backend in ('pyannote','speechbrain'):
        with pytest.raises(ValueError,match='Sherpa'):
            d.diarize_video.__wrapped__('video',backend=backend,cues=[(0,1000)])

def test_cancel(monkeypatch):
    def once(*args,**kwargs): raise InterruptedError('cancel')
    monkeypatch.setattr(d,'_diarize_once',once)
    with pytest.raises(InterruptedError): d.diarize_video.__wrapped__('video',backend='sherpa_onnx')
