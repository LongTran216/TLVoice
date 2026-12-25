import copy
import pytest
from test_rc528_av_fusion import fixture
from vnvoice.visual_identity_review import review_identity


def setup():
    a,v=fixture(); a['rows'][0].update(locked=False,text='target')
    for i in range(2,8):
        a['rows'].append(dict(row=i,start_ms=i*3000,end_ms=i*3000+2000,label='A' if i<4 else 'B',text=str(i),locked=i==7))
    return a,v,[(2,'A'),(3,'A'),(4,'B'),(5,'B')]


def test_cross_scene_and_offscreen():
    a,v,s=setup(); original=copy.deepcopy((a,v))
    def run(report,review,anchors,**kw):
        assert kw['selected_rows']==[1,6]
        return {'results':[dict(row=i,status='proposed_for_manual_approval',identity='B') for i in kw['selected_rows']]}
    out=review_identity(a,v,s,run)
    assert out['rows'][0]['status']=='label_conflict_review'
    assert out['rows'][1]['status']=='label_agrees'
    assert len(out['profiles']['B'])==2
    assert out['rows'][0]['visual_links'] and not out['rows'][1]['visual_links']
    assert (a,v)==original


def test_abstention():
    a,v,s=setup()
    out=review_identity(a,v,s,lambda *args,**kw:{'results':[dict(row=1,status='ambiguous',identity='B')]})
    assert not out['profiles'] and all(r['proposed_identity'] is None for r in out['rows'])


def test_bad_anchors():
    a,v,s=setup()
    with pytest.raises(ValueError): review_identity(a,v,[(2,'Nam'),(3,'Nam')],lambda *a,**k:None)


def test_source_mismatch():
    a,v,s=setup(); v['source']=['wrong']
    with pytest.raises(ValueError): review_identity(a,v,s,lambda *a,**k:None)


def test_existing_acoustic_engine_bridge():
    import numpy as np
    from vnvoice.speaker_acoustic_fusion import propose
    a,v,s=setup()
    def read(lo,hi):
        t=np.arange((hi-lo)*16)/16000
        return (.1*np.sin(2*np.pi*(150+lo/1000)*t)).astype(np.float32)
    def run(report,review,anchors,**kw):
        # Distinct synthetic PCM; model output simulated by known cue frequency.
        def extract(x):
            f=np.argmax(abs(np.fft.rfft(x)))*16000/len(x)
            return [1.,0.] if 154<=f<=160 else [0.,1.]
        return propose(report,review,anchors,read,extract,**kw)
    out=review_identity(a,v,s,run)
    assert out['acoustic']['calls']==6
    assert out['rows'][0]['status']=='label_conflict_review'
    assert out['rows'][1]['status']=='label_agrees'
