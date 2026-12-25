from types import SimpleNamespace as S
import wave
import pytest
from vnvoice.recognition_director import strong_row, digital_silence
from vnvoice.adaptive_asr import retry_segments
from test_rc121_coverage import row, Model
from test_rc149_pipeline_recovery import make_pcm, run


def test_high_score_requires_complete_words():
    r=row(0,3,'你好',-.1)
    r.words=[S(start=.1,end=.5,word='你',probability=.99)]
    assert not strong_row(r)
    r.words.append(S(start=.5,end=1,word='好',probability=.99))
    assert strong_row(r)
    r.words[1].end=4
    assert not strong_row(r)


def test_lean_retry_preserves_disputed_text(tmp_path):
    old=row(1,2,'你好世界',-1.5)
    out,report=run(Model(['你好']),make_pcm(tmp_path),[old],[(16000,32000)])
    assert out==[old]
    assert report['uncertain_existing'][0]['candidate']=='你好'


def test_lean_retry_accepts_matching_content(tmp_path):
    old=row(1,2,'你好',-1.5)
    out,report=run(Model(['你好']),make_pcm(tmp_path),[old],[(16000,32000)])
    # RC874 protects an existing cue against a large end-time change.
    assert out==[old]
    assert report['timing_review_candidates'][0]['reason']=='retry_agrees_text_not_timing'
    assert not report['uncertain_existing']


def test_legacy_retry_preserves_disputed_text(tmp_path):
    old=row(1,2,'你好世界',-1.5)
    model=Model(['你好'])
    out=retry_segments(model,make_pcm(tmp_path),[old],'zh',{'beam_size':3},10)
    assert model.calls==1 and out==[old]


def test_chunked_silence_preserves_position(tmp_path):
    path=tmp_path/'zero.wav'
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(b'\0\0'*32000+b'\x01\0')
    with wave.open(str(path),'rb') as f:
        f.setpos(12)
        assert digital_silence(f,0,2)
        assert not digital_silence(f,0,3)
        assert f.tell()==12
