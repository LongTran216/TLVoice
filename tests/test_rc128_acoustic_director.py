import numpy as np
from test_rc121_coverage import pcm, Model, row
from test_rc126_stereo_recall import stereo
from vnvoice.acoustic_director import rank_views
from vnvoice.coverage_asr import audit_coverage


def test_cancellation_prioritizes_channels():
    x=np.ones(1600,dtype=np.float32)*.1
    order,p=rank_views(x*0,np.stack([x,-x],axis=1))
    assert order==['channel0','channel1','bandpass'] and p['stereo_priority']


def test_normal_mix_preserves_bandpass_first():
    x=np.ones(1600,dtype=np.float32)*.1
    assert rank_views(x,np.stack([x,x],axis=1))[0]==['bandpass','channel0','channel1']


def test_mono_and_no_bandpass():
    assert rank_views(np.zeros(10),bandpass=False)[0]==[]


def test_adaptive_early_confirmation(pcm,stereo):
    m=Model(['好','','好'])
    out,r=audit_coverage(m,pcm,pcm,[],'zh',3,{'beam_size':6},bandpass=pcm,stereo=stereo,adaptive=True)
    assert r['stereo_priority_regions']==1 and r['third_pass']==0 and m.calls==3 and out[0].text=='好'


def test_adaptive_does_not_drop_bandpass(pcm,stereo):
    m=Model(['好','','','','好'])
    out,r=audit_coverage(m,pcm,pcm,[],'zh',3,{'beam_size':6},bandpass=pcm,stereo=stereo,adaptive=True)
    assert r['third_pass']==1 and m.calls==5 and out[0].text=='好'


def test_memory_reuse_context(pcm):
    old=row(.2,1.2,'原文')
    class M:
        calls=0
        def transcribe(self,audio,**kw):
            self.calls+=1
            return iter([]),None
    m=M(); _,r=audit_coverage(m,pcm,pcm,[old],'zh',1.4,{'beam_size':6},contextual=True,adaptive=True)
    assert r['decode_calls']==m.calls==6 and r['memory_hits']==2
