import wave
from types import SimpleNamespace as S
from vnvoice.recognition_director import build_plan, strong_row, digital_silence
from vnvoice.coverage_asr import audit_coverage
from test_rc121_coverage import pcm, row, Model


def test_mode_not_overridden():
    for mode,beam in [('fast',2),('balanced',4),('adaptive',3),('manual',7),('precise',6),('speech_first',6),('speech_first_speaker',6)]:
        plan=build_plan(mode,'medium',7,True)
        assert plan['mode']==mode and plan['options']['beam_size']==beam
        assert plan['audit']==(mode!='fast')
        assert not build_plan(mode,'medium',7,True,False)['audit']


def test_strong_requires_word_evidence():
    r=row(0,3,score=-.1)
    assert not strong_row(r)
    r.words=[S(probability=.95,start=0,end=3,word=r.text)]
    assert strong_row(r)
    r.words.append(S(probability=.4))
    assert not strong_row(r)


def test_selective_vs_deep(pcm):
    # This test exercises confidence policy, not silent-cue detection.
    with wave.open(str(pcm),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b"\x01\x00"*48000)
    r=row(0,3,score=-.1); r.words=[S(probability=.95,start=0,end=3,word=r.text)]
    m=Model([])
    out,report=audit_coverage(m,pcm,pcm,[r],'zh',3,{'beam_size':3},contextual=True,selective=True)
    assert out==[r] and m.calls==0 and len(report['deferred_confident'])==1
    m=Model(['',''])
    out,report=audit_coverage(m,pcm,pcm,[r],'zh',3,{'beam_size':6},contextual=True)
    assert out==[r] and m.calls==2 and not report['deferred_confident']


def test_zero_only(pcm,tmp_path):
    m=Model([])
    _,report=audit_coverage(m,pcm,pcm,[],'zh',3,{'beam_size':3},contextual=True,selective=True)
    assert m.calls==0 and len(report['digital_silence_skipped'])==1
    p=tmp_path/'quiet.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*48000)
    with wave.open(str(p),'rb') as f:
        f.setpos(7); assert not digital_silence(f,0,3); assert f.tell()==7
    m=Model(['',''])
    _,report=audit_coverage(m,p,p,[],'zh',3,{'beam_size':3},selective=True)
    assert m.calls==2 and not report['digital_silence_skipped']
