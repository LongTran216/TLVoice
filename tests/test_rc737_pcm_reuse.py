import wave
from types import SimpleNamespace as S
import numpy as np
import pytest
from vnvoice.coverage_asr import audit_coverage


def wav(p, data):
    with wave.open(str(p),'wb') as f:
        f.setparams((1 if data.ndim==1 else 2,2,16000,0,'NONE',''))
        f.writeframes(data.astype('<i2').tobytes())
    return p


def test_reuse_preserves_distinct_views(tmp_path):
    x=np.arange(16000,dtype=np.int16)%1000+1000
    a=wav(tmp_path/'a.wav',x); b=wav(tmp_path/'b.wav',x*2)
    st=wav(tmp_path/'st.wav',np.stack([x*3,x*4],axis=1))
    class Model:
        def __init__(self): self.inputs=[]
        def transcribe(self,audio,**kw):
            self.inputs.append(audio.copy())
            return iter([]),None
    model=Model()
    out,r=audit_coverage(model,a,b,[],'zh',1,{'beam_size':5},adaptive=True,stereo=st)
    assert out==[] and r['decode_calls']==4 and r['pcm_reads']==3
    assert r['pcm_read_hits']==3 and r['pcm_bytes_avoided']==160000
    from vnvoice.speech_preprocessing import conservative_gain
    expected=[conservative_gain(x.astype(np.float32)/32768), (x*2).astype(np.float32)/32768,
              conservative_gain((x*4).astype(np.float32)/32768), conservative_gain((x*3).astype(np.float32)/32768)]
    for got,want in zip(model.inputs,expected): np.testing.assert_array_equal(got,want)


def test_nonadaptive_no_raw_cache(tmp_path):
    a=wav(tmp_path/'a.wav',np.ones(16000,dtype=np.int16))
    class Model:
        def transcribe(self,audio,**kw): return iter([]),None
    _,r=audit_coverage(Model(),a,a,[],'zh',1,{'beam_size':5})
    assert r['pcm_reads']==2 and r['pcm_read_hits']==0


def test_separate_windows_not_reused(tmp_path):
    x=np.concatenate([np.full(16000,1000,dtype=np.int16),np.full(16000,2000,dtype=np.int16),np.full(16000,3000,dtype=np.int16)])
    a=wav(tmp_path/'a.wav',x)
    class Model:
        def __init__(self): self.inputs=[]
        def transcribe(self,audio,**kw): self.inputs.append(audio.copy()); return iter([]),None
    m=Model(); row=S(start=1.,end=2.,text='你好',avg_logprob=-.1,no_speech_prob=.01,compression_ratio=1.,words=[])
    _,r=audit_coverage(m,a,a,[row],'zh',3,{'beam_size':5},adaptive=True)
    assert r['pcm_reads']==4 and r['pcm_read_hits']==0
    assert m.inputs[1][0]==np.float32(1000/32768) and m.inputs[3][0]==np.float32(3000/32768)
