from vnvoice.character_identity_audit import balanced_targets
from vnvoice.visual_identity_review import review_identity
from test_rc529_visual_identity import setup
from collections import defaultdict


def test_priority_fairness_and_locks():
    rows={i:dict(start_ms=i*2000,label='A' if i%2 else 'B',locked=i==9) for i in range(1,11)}
    base=balanced_targets(rows,defaultdict(list),{10})
    priority={5,6,7,8,9,10}
    out=balanced_targets(rows,defaultdict(list),{10},priority=priority)
    assert set(out)==set(base) and len(out)==len(base)
    assert out[:4:2]==[i for i in base if i in priority][:2]
    assert out[1:4:2]==[i for i in base if i not in priority][:2]
    assert 9 not in out and 10 not in out


def test_priority_in_actual_bridge():
    a,v,s=setup(); a['rows'][5]['reason']='ambiguous'
    def run(*args,**kw):
        assert kw['selected_rows']==[6,1]
        assert kw['budget']==5
        return {'results':[]}
    out=review_identity(a,v,s,run,budget=5)
    assert out['priority_rows']==[6]
    assert all(r['proposed_identity'] is None for r in out['rows'])


def test_no_priority_preserves_order():
    rows={i:dict(start_ms=i*2000,label='A',locked=False) for i in range(1,5)}
    assert balanced_targets(rows,defaultdict(list),set(),priority={99})==[1,2,3,4]


def test_limited_embedding_budget_reaches_flagged_row():
    import numpy as np
    from vnvoice.speaker_acoustic_fusion import propose
    a,v,s=setup()
    def read(lo,hi):
        t=np.arange((hi-lo)*16)/16000
        return (.1*np.sin(2*np.pi*(150+lo/1000)*t)).astype(np.float32)
    def run(report,review,anchors,**kw):
        def extract(x):
            f=np.argmax(abs(np.fft.rfft(x)))*16000/len(x)
            return [1.,0.] if 154<=f<=160 else [0.,1.]
        return propose(report,review,anchors,read,extract,**kw)
    old=review_identity(a,v,s,run,budget=5)
    a['rows'][5]['reason']='ambiguous'
    new=review_identity(a,v,s,run,budget=5)
    def status(result,row):
        return next(r['status'] for r in result['rows'] if r['row']==row)
    assert status(old,6)=='insufficient_acoustic_evidence'
    assert status(new,6)=='label_agrees'
    assert new['acoustic']['calls']==old['acoustic']['calls']==5
