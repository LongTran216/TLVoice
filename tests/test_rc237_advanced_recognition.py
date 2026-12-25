"""RC237: bounded verification, exact OCR reuse, CTC parity and voice sample conflict."""
import math
import sys
import threading
import types
import wave
from types import SimpleNamespace as S
import numpy as np
import pytest
from vnvoice.ctc_alignment import align_logits
from vnvoice.adaptive_asr import retry_segments, suspicious
from vnvoice.inference_director import InferenceDirector
from vnvoice.video_ocr import ExactFrameCache, cached_window
from vnvoice.speaker_casting import classify_pitch, classify_pitch_samples, estimate_pitch


def reference_ctc(logits, ids, blank, min_token_prob=.35):
    # RC236 recurrence, deliberately independent of the new work-buffer recurrence.
    x=np.asarray(logits,dtype=np.float64).copy()
    t,v=x.shape; n=2*len(ids)+1
    x-=x.max(axis=1,keepdims=True); x-=np.log(np.exp(x).sum(axis=1,keepdims=True))
    labels=np.full(n,blank,dtype=int); labels[1::2]=ids
    skip=np.zeros(n,dtype=bool); skip[3::2]=labels[3::2]!=labels[1:-2:2]
    prev=np.full(n,-np.inf); prev[0]=0
    back=np.zeros((t,n),dtype=np.int8)
    for k in range(t):
        one=np.r_[-np.inf,prev[:-1]]; two=np.r_[-np.inf,-np.inf,prev[:-2]]; two[~skip]=-np.inf
        choices=np.stack((prev,one,two)); best=choices.argmax(axis=0); back[k]=best
        prev=choices[best,np.arange(n)]+x[k,labels]
    state=n-1 if prev[-1]>=prev[-2] else n-2
    if not np.isfinite(prev[state]): return None
    positions=[[] for _ in ids]
    for k in range(t-1,-1,-1):
        if state%2: positions[state//2].append(k)
        state-=int(back[k,state])
    if any(not p or float(np.exp(x[p,ids[i]]).max())<min_token_prob for i,p in enumerate(positions)): return None
    return min(positions[0]),max(positions[-1])+1


@pytest.mark.parametrize('seed',range(10))
def test_ctc_parity_random_and_ties(seed):
    rng=np.random.default_rng(seed)
    for _ in range(20):
        t=int(rng.integers(1,45)); ids=rng.integers(1,6,size=int(rng.integers(1,10))).tolist()
        x=rng.integers(-3,4,size=(t,6)).astype(float)
        for prob in (.1,.35,.8):
            assert align_logits(x,ids,0,min_token_prob=prob)==reference_ctc(x,ids,0,prob)


def row(score=-1.5):
    return S(start=1.,end=2.,text='xin chào',avg_logprob=score,no_speech_prob=.1,compression_ratio=1.,words=[])


def wav(path, data):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(data)
    return path


def test_budget_rejection_preserves_original(tmp_path):
    source=wav(tmp_path/'a.wav',bytes(32000*10)); old=row(); report={}
    budget=InferenceDirector(10); budget.report['call_limit']=0
    class Model:
        def transcribe(self,*args,**kwargs): pytest.fail('called beyond budget')
    result=retry_segments(Model(),source,[old],'vi',{'beam_size':3},10,inference=budget,report=report)
    assert result==[old] and report['budget_denied']==1 and report['deferred']==1
    assert budget.report['calls']==0 and budget.report['denied']==1


def test_retry_charges_lazy_iteration_and_keeps_text(tmp_path):
    source=wav(tmp_path/'a.wav',bytes(32000*10)); old=row(None); report={}
    budget=InferenceDirector(10)
    class Model:
        def transcribe(self,*args,**kwargs):
            def generate():
                assert budget.report['calls']==1
                yield S(start=.2,end=1.2,text=old.text,avg_logprob=-.2,no_speech_prob=.1,compression_ratio=1.,words=[])
            return generate(),None
    result=retry_segments(Model(),source,[old],'vi',{'beam_size':3},10,inference=budget,report=report)
    assert len(result)==1 and result[0].text==old.text and report['accepted']==1
    assert budget.report['engines']['whisper_retry']['calls']==1


@pytest.mark.parametrize('value',[None,float('nan'),float('inf'),'bad',1.0])
def test_invalid_logprob_suspicious(value):
    assert suspicious(row(value))


def test_zero_vad_window_skips_but_nonzero_not_skipped(tmp_path,monkeypatch):
    from vnvoice.speech_first import scan
    calls=[]
    module=types.ModuleType('faster_whisper.vad');module.VadOptions=lambda **kw:kw
    def vad(x,*args,**kw):
        calls.append(len(x));return []
    module.get_speech_timestamps=vad
    monkeypatch.setitem(sys.modules,'faster_whisper',types.ModuleType('faster_whisper'))
    monkeypatch.setitem(sys.modules,'faster_whisper.vad',module)
    report={}
    source=wav(tmp_path/'zero.wav',bytes(32000*65))
    assert scan(source,{},acoustic_report=report)==([],65*16000)
    assert not calls and report['vad_zero_windows']==2
    source=wav(tmp_path/'quiet.wav',bytes(31998)+b'\x01\0')
    assert scan(source,{})==([],16000) and len(calls)==1


def test_truncated_vad_pcm_rejected(tmp_path):
    from vnvoice.speech_first import scan
    source=wav(tmp_path/'truncated.wav',bytes(32000)); source.write_bytes(source.read_bytes()[:-10])
    with pytest.raises(ValueError,match='PCM'): scan(source,{},gate=lambda x:[])


def test_hash_once_per_batched_refinement_frame(monkeypatch):
    class Reader:
        def batch(self,images,cancel=None): return [(str(im[0,0]),.95) for im in images]
        def __call__(self,image): pytest.fail('unexpected scalar OCR')
    r=Reader(); cache=ExactFrameCache(r); keys=[]; original=cache.key
    def counted(im): keys.append(im); return original(im)
    monkeypatch.setattr(cache,'key',counted)
    images=[np.full((8,12),i%3,dtype=np.uint8) for i in range(24)]
    assert list(cached_window(iter(enumerate(images)),r,cache))==[(i,str(i%3),.95) for i in range(24)]
    assert len(keys)==24 and cache.calls==3


def test_prefetch_iterator_and_non_contiguous_key():
    a=np.arange(48,dtype=np.uint8).reshape(6,8)[:,::2]
    b=np.ascontiguousarray(a); assert ExactFrameCache.key(a)==ExactFrameCache.key(b)
    class R:
        def batch(self,images,cancel=None): return [int(im.sum()) for im in images]
    c=ExactFrameCache(R()); assert c.prefetch(iter([a,b]))==1 and c(a)==int(a.sum())


def test_exact_foreground_masks_are_reused(monkeypatch):
    from vnvoice import foreground_visual as fg
    from test_rc155_foreground_dubbing import frame
    original=fg.foreground_key; count=[]
    def key(im): count.append(im); return original(im)
    monkeypatch.setattr(fg,'foreground_key',key)
    r=lambda im:('new' if im[32,44]>210 else 'old',.99)
    group=[(i,frame(0,i==6)) for i in range(12)]
    cache=ExactFrameCache(r); results=fg.read_foreground_group(group,r,cache)
    assert [v[1] for v in results]==['old']*6+['new']+['old']*5
    assert len(count)==2 and cache.calls==2


def test_conflicting_independent_pitch_samples_veto_majority():
    assert 'Thiên nam' in classify_pitch([110]*120+[250]*18)[0]
    assert classify_pitch_samples([[110]*120,[250]*18])[0]=='Chưa xác định'
    assert 'Thiên nam' in classify_pitch_samples([[110]*60,[115]*50])[0]
    assert estimate_pitch(np.full(16000,np.nan))==[]
