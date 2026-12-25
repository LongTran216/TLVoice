import itertools
from threading import Event
import numpy as np
import pytest
from vnvoice.recovery_policy import rank_evidence_groups
from vnvoice.recovery_strategy import materially_distinct_view

@pytest.mark.parametrize('music',[False,True])
def test_rank_equivalence_all_spectral_combinations(monkeypatch,music):
    from vnvoice import dialogue_recovery, background_intelligence
    kinds=['out_of_band','unknown','stable_spectrum','variable_spectrum']
    scores=dict(zip(kinds,[0,1,2,2 if music else 3]))
    groups=[(i*5000,i*5000+4000,[(i*5000+j*1000,i*5000+j*1000+800) for j in range(3)]) for i in range(64)]
    combos=list(itertools.product(kinds,repeat=3))
    calls=[]
    def pcm(stream,a,b):
        calls.append(a);return (a//16//5000,(a//16%5000)//1000)
    monkeypatch.setattr(dialogue_recovery,'_pcm',pcm)
    monkeypatch.setattr(background_intelligence,'profile',lambda x:{'kind':combos[x[0]][x[1]]})
    expected=sorted(groups,key=lambda g:(-max(scores[k] for k in combos[g[0]//5000]),-2400,g[0]))
    assert rank_evidence_groups(groups,None,music=music)==expected
    assert len(calls)==(112 if music else 148)

def test_rank_keeps_zero_priority_and_empty_groups(monkeypatch):
    from vnvoice import dialogue_recovery, background_intelligence
    monkeypatch.setattr(dialogue_recovery,'_pcm',lambda *a:None)
    monkeypatch.setattr(background_intelligence,'profile',lambda x:{'kind':'out_of_band'})
    groups=[(0,1000,[(0,1000)]),(2000,3000,[])]
    assert rank_evidence_groups(groups,None)==groups[::-1]

def test_rank_cancellation_at_ceiling(monkeypatch):
    from vnvoice import dialogue_recovery, background_intelligence
    stop=Event()
    monkeypatch.setattr(dialogue_recovery,'_pcm',lambda *a:None)
    def profile(x):
        stop.set();return {'kind':'variable_spectrum'}
    monkeypatch.setattr(background_intelligence,'profile',profile)
    with pytest.raises(InterruptedError):rank_evidence_groups([(0,1000,[(0,1000)])],None,stop)

def test_identical_waveform_avoids_norm(monkeypatch):
    a=np.arange(16000,dtype=np.float32)
    monkeypatch.setattr(np.linalg,'norm',lambda *a:pytest.fail('unnecessary norm'))
    assert not materially_distinct_view(a,a)
