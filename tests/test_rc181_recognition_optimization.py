import random
import wave
from unittest.mock import patch
from vnvoice.interval_index import IntervalIndex
from vnvoice.omission_recovery import recover_omissions
from vnvoice.recall_verifier import confirm_pending
from vnvoice.inference_director import InferenceDirector
from vnvoice.video_tools import Cue
from test_rc133_omission_recovery import report
from test_rc121_coverage import pcm


def test_interval_index_exact():
    rng=random.Random(181)
    rows=[(a,a+rng.randint(1,100)) for a in [rng.randint(0,1000) for _ in range(500)]]
    rows += [(0,1000),(100,200),(100,200),(200,300),(200,200)]
    idx=IntervalIndex(rows,lambda r:r)
    for a in range(0,1100,7):
        for b in [a+1,a+25,a+100]:
            assert idx.hits(a,b)==[i for i,(x,y) in enumerate(rows) if min(b,y)>max(a,x)]
    assert idx.hits(10,10)==[]


def test_omission_cache_skips_samples(pcm,tmp_path):
    c=Cue(200,1200,'你走'); r=report()
    expected=recover_omissions([c],pcm,r,lambda *_:(100,800),checkpoint=tmp_path)
    with patch.object(wave.Wave_read,'readframes',side_effect=AssertionError('unexpected PCM read')):
        r=report(); actual=recover_omissions([c],pcm,r,None,checkpoint=tmp_path)
    assert actual==expected and r['ctc_cache_hits']==1


def test_denied_sherpa_skips_pcm(pcm):
    d=InferenceDirector(1)
    for _ in range(6):
        with d.attempt('ctc',.1): pass
    r=dict(unresolved=[dict(start=0.,end=1.)],independent_checked=0,independent_recovered=0,recovered=0)
    with patch.object(wave.Wave_read,'readframes',side_effect=AssertionError('unexpected PCM read')):
        assert confirm_pending([],[(0.,1.,[])],pcm,None,r,inference=d)==[]
    assert r['independent_inference_deferred']==1 and d.report['denied']==1


def test_hybrid_plan_original_order_and_overlap():
    from vnvoice.subtitle_recovery import plan
    def visual(a,b):
        return dict(start_ms=a,end_ms=b,text='今天价格很贵',confidence=.98,count=5,review=False)
    rows=[visual(4000,5000),visual(1000,2000),visual(2000,3000),visual(2500,3500),visual(5000,6000)]
    speech=[dict(start_ms=4200,end_ms=4800,text='价格很贵')]
    audit={}; plans=plan(dict(visual_original=rows,result=speech),audit=audit)
    assert [p['visual_index'] for p in plans]==[1,4,0]
    assert plans[-1]['output_index']==0 and audit['eligible']==3


def test_invalid_interval_keeps_omission_protection(pcm):
    c=Cue(200,1200,'你走'); other=Cue(500,500,'其他'); r=report()
    assert recover_omissions([c,other],pcm,r,lambda *_: (_ for _ in ()).throw(AssertionError('unexpected inference')))==[c,other]
    assert r['omission_recovered']==0
