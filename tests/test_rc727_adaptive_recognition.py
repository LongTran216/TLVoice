"""Budget-aware retry planning, with real PCM and a fake decoder."""
import wave
from types import SimpleNamespace as S
import pytest
from vnvoice.adaptive_asr import retry_segments


def row(a,b,score=-1.5,text='hello'):
    return S(start=a,end=b,text=text,avg_logprob=score,no_speech_prob=.1,compression_ratio=1.,words=[])


def run(tmp_path,rows,duration,physical=None):
    path=tmp_path/'source.wav'
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(bytes(int((duration if physical is None else physical)*16000)*2))
    class Model:
        calls=[]
        def transcribe(self,audio,**kwargs):
            self.calls.append(len(audio))
            return iter([]),None
    m=Model(); report={}; progress=[]
    out=retry_segments(m,path,rows,'en',{'beam_size':3},duration,report=report,progress=lambda d,t,s:progress.append((d,t)))
    assert out==rows
    assert sum(m.calls)<=int(duration*.2*16000)
    assert progress==sorted(progress)
    return m.calls,report


def test_longest_uncertain_cue_does_not_starve_feasible_cue(tmp_path):
    calls,r=run(tmp_path,[row(0,3,-2),row(4,5)],10)
    assert len(calls)==1 and calls[0]==22400
    assert r['infeasible']==1 and r['planned']==1 and r['deferred']==1


def test_overlap_is_not_partial_retry(tmp_path):
    calls,r=run(tmp_path,[row(1,3,-2),row(2,4,-.1),row(5,6)],20)
    assert len(calls)==1 and r['infeasible']==1 and r['planned']==1


def test_physical_pcm_limit(tmp_path):
    calls,r=run(tmp_path,[row(1,2,-1.5),row(8,9,-2)],10,physical=6)
    assert len(calls)==1 and r['infeasible']==1


def test_optional_padding_dropped_before_core(tmp_path):
    calls,r=run(tmp_path,[row(1,3)],10)
    assert calls==[32000] and r['padding_reduced']==1 and r['planned']==1


def test_budget_reservation_can_choose_later_shorter_cue(tmp_path):
    rows=[row(0,2,-3),row(3,5,-2),row(6,6.5,-1.5)]+[row(i,i+.2,-.1) for i in (7,8,9,10,11)]
    calls,r=run(tmp_path,rows,15)
    assert len(calls)==2 and r['planned']==2 and r['budget_deferred']==1
    assert r['deferred']==1


def test_group_gap_not_allowed_to_overrun_reserved_budget(tmp_path):
    rows=[row(.5,1.5,-2),row(2.3,3.3,-2)]+[row(i,i+.1,-.1) for i in (4,5,6,7,8,9)]
    calls,r=run(tmp_path,rows,14)
    assert len(calls)==2 and r['planned']==2 and r['planned_groups']==2
    assert r['deferred']==0


def test_shared_padding_not_double_charged(tmp_path):
    rows=[row(1,2,-2),row(2.1,3.1,-1.5)]+[row(i,i+.1,-.1) for i in (4,5,6,7,8,9)]
    calls,r=run(tmp_path,rows,12.5)
    assert r['planned']==2 and r['padding_reduced']==0
    assert len(calls)==1 and sum(calls)==40000
    assert r['planned_samples']==r['decoded_samples']==40000


def test_randomized_budget_invariants(tmp_path):
    import random
    rng=random.Random(727)
    for _ in range(100):
        rows=[]; pos=.1
        for i in range(20):
            end=pos+rng.uniform(.35,2.5)
            rows.append(row(pos,end,-rng.uniform(1.1,3)))
            pos=end+rng.uniform(0,.7)
        calls,r=run(tmp_path,rows,pos+1)
        assert r['planned']<=5 and r['deferred']==r['eligible']-r['planned']
        assert sum(calls)==r['planned_samples']==r['decoded_samples']
