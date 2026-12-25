import wave
from types import SimpleNamespace as S
from test_rc356_deep_recall import Model, row, wav
from test_rc359_independent_gap import Recognizer, pcm
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.independent_gap_review import independent_review
from vnvoice import chinese_asr as ca


def test_deep_resume(tmp_path):
    p=wav(tmp_path/'audio.wav'); cache=tmp_path/'cache'
    m=Model([[row(.7,1.1,'新')],[]]); args=([(1000,2000),(3000,4000)],[],'zh',{'beam_size':3,'patience':1})
    with wave.open(str(p),'rb') as f: first=recover_residual(m,f,*args,checkpoint=cache)
    m2=Model([])
    with wave.open(str(p),'rb') as f: second=recover_residual(m2,f,*args,checkpoint=cache)
    assert first==second and len(m.calls)==2 and not m2.calls
    assert second.deep_report["reused"]==2 and second.deep_report["checked"]==0
    (cache/'gap-deep-3000-4000.json').write_text('bad')
    m3=Model([[]])
    with wave.open(str(p),'rb') as f: assert recover_residual(m3,f,*args,checkpoint=cache)==first
    assert len(m3.calls)==1


def test_independent_resume(pcm,tmp_path,monkeypatch):
    model=tmp_path/'model'; model.mkdir(); (model/'tokens.txt').write_text('x')
    m=Recognizer(); monkeypatch.setattr(ca,'resolve_gap_verifier',lambda *a:('sensevoice',{'path':str(model)},'')); monkeypatch.setattr(ca,'create_recognizer',lambda *a:m)
    args=([(i*1000,i*1000+500) for i in range(40)],[],'zh','sensevoice')
    def run():
        with wave.open(str(pcm),'rb') as f: return independent_review(f,*args,checkpoint_root=tmp_path/'cache',wav=pcm)
    a=run(); b=run(); c=run()
    assert len(a)==32 and len(b)==len(c)==40 and m.calls==40
    assert b.independent_report['reused']==32 and b.independent_report['checked']==8 and c.independent_report['checked']==0
    assert len(c.independent_report['approximate'])==40
    (model/'tokens.txt').write_text('changed'); d=run(); assert d.independent_report['reused']==0 and m.calls==72


def test_unknown_event_does_not_starve_later_regions(pcm,tmp_path,monkeypatch):
    model=tmp_path/'model'; model.mkdir(); m=Recognizer(event='')
    monkeypatch.setattr(ca,'resolve_gap_verifier',lambda *a:('sensevoice',{'path':str(model)},'')); monkeypatch.setattr(ca,'create_recognizer',lambda *a:m)
    args=([(i*1000,i*1000+500) for i in range(40)],[],'zh','sensevoice')
    for _ in range(2):
        with wave.open(str(pcm),'rb') as f: out=independent_review(f,*args,checkpoint_root=tmp_path/'cache',wav=pcm)
        assert not out
    assert m.calls==40 and out.independent_report['reused']==32 and out.independent_report['deferred']==0
