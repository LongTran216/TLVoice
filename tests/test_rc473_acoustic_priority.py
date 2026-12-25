import wave
import numpy as np
from vnvoice import chinese_asr as ca, recovery_policy as rp
from vnvoice.independent_gap_review import independent_review
from test_rc359_independent_gap import Recognizer
from test_rc342_acoustic_planning import write


def setup(monkeypatch):
    m=Recognizer()
    monkeypatch.setattr(ca,'resolve_gap_verifier',lambda *a:('sensevoice',{'path':'fake'},''))
    monkeypatch.setattr(ca,'create_recognizer',lambda *a:m)
    return m


def test_priority_under_budget(tmp_path,monkeypatch):
    m=setup(monkeypatch)
    p=write(tmp_path/'x.wav',np.full(48000,1000,dtype=np.int16))
    monkeypatch.setattr(rp,'rank_evidence_groups',lambda groups,*a:list(reversed(groups)))
    with wave.open(str(p),'rb') as f:
        out=independent_review(f,[(0,500),(2000,2500)],[],'zh','sensevoice',budget=rp.DecodeBudget(1,1))
    assert m.calls==1 and out[0].start_ms==2000
    assert out.independent_report['acoustic_ranked'] and out.independent_report['deferred']==1


def test_no_ranking_when_all_fit(tmp_path,monkeypatch):
    m=setup(monkeypatch)
    p=write(tmp_path/'x.wav',np.full(48000,1000,dtype=np.int16))
    def fail(*a): raise AssertionError('unnecessary ranking')
    monkeypatch.setattr(rp,'rank_evidence_groups',fail)
    with wave.open(str(p),'rb') as f:
        out=independent_review(f,[(0,500),(2000,2500)],[],'zh','sensevoice')
    assert m.calls==2 and not out.independent_report['acoustic_ranked']


def test_long_target_clipped_and_split(tmp_path,monkeypatch):
    m=setup(monkeypatch)
    p=write(tmp_path/'x.wav',np.full(40*16000,1000,dtype=np.int16))
    with wave.open(str(p),'rb') as f:
        out=independent_review(f,[(-100,50000)],[],'zh','sensevoice')
    assert m.calls==2 and [(c.start_ms,c.end_ms) for c in out]==[(0,20000),(20000,40000)]
