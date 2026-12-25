from types import SimpleNamespace as S
from pathlib import Path
import shutil
import pytest
from vnvoice.preset_display import PresetDisplay
from vnvoice.cue_risk import review_rows
from vnvoice.video_tools import Cue

class Signal:
    def __init__(self): self.callbacks=[]
    def connect(self,fn): self.callbacks.append(fn)
    def emit(self):
        for fn in self.callbacks: fn()

class Combo:
    keys=['','smart','cpu','precision']
    index=0
    def findData(self,key): return self.keys.index(key)
    def setCurrentIndex(self,index): self.index=index
    def currentData(self): return self.keys[self.index]


def test_preset_selection_and_manual_change():
    c=Combo(); state=['manual',False]; changed=Signal()
    display=PresetDisplay(c,[lambda:tuple(state)],[changed])
    def apply(key):
        state[:]=[key,True]; changed.emit(); return True
    assert c.currentData()==''
    assert display.activate('smart',apply) and c.currentData()=='smart'
    state[1]=False; changed.emit(); assert c.currentData()==''
    state[1]=True; changed.emit(); assert c.currentData()=='smart'
    assert display.activate('cpu',apply) and c.currentData()=='cpu'
    assert display.activate('',apply) is False and c.currentData()=='cpu'


def test_failed_selection_preserves_previous_effective_display():
    c=Combo(); state=['old']; display=PresetDisplay(c,[lambda:tuple(state)],[])
    assert display.activate('smart',lambda k:True)
    c.setCurrentIndex(3)
    assert not display.activate('precision',lambda k:False)
    assert c.currentData()=='smart'
    state[0]='changed'; display.sync(); assert c.currentData()==''


def test_shared_adaptive_point_region_checkpoint(tmp_path,monkeypatch):
    from test_rc551_point_asr import make_wav
    from vnvoice import point_asr, dialogue_recovery, region_asr, model_manager, decoded_audio_cache
    src=tmp_path/'src.wav'; make_wav(src,4)
    model=tmp_path/'model.bin'; model.write_bytes(b'fake')
    monkeypatch.setattr(model_manager,'inspect_model',lambda m:{'ready':True,'path':str(model)})
    def prepare(src,dst,**kw): shutil.copyfile(src,dst); return {'recovered':False}
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',prepare)
    monkeypatch.setattr(point_asr,'prepare_point_audio',lambda src,dst,a,b,**kw:prepare(src,dst))
    monkeypatch.setattr(point_asr,'residual_window',lambda *a:None)
    calls=[]
    class Lazy:
        def __init__(self,*a): pass
        def close(self,**kw): pass
        def transcribe(self,x,**kw):
            calls.append(kw)
            return iter([S(start=.1,end=.5,text='hello',words=[])]),S(language='en')
    monkeypatch.setattr(region_asr,'_LazyRegionModel',Lazy)
    cp=tmp_path/'cache'
    p=point_asr.recognize_point.__wrapped__(src,0,4000,'en','small',checkpoint_dir=cp)
    r=dialogue_recovery.recognize_timeline_regions.__wrapped__(src,[(0,4000)],'en','small',checkpoint_dir=cp)
    assert [(c.start_ms,c.end_ms,c.text) for c in p]==[(c.start_ms,c.end_ms,c.text) for c in r]
    assert len(calls)==1
    model.write_bytes(b'changed')
    dialogue_recovery.recognize_timeline_regions.__wrapped__(src,[(0,4000)],'en','small',checkpoint_dir=cp)
    assert len(calls)==2


def test_region_retry_positive_reused_but_empty_not_saved(tmp_path):
    from vnvoice.regional_acoustic_evidence import retry_region
    import numpy as np
    audio=np.ones(16000,dtype=np.float32); folder=tmp_path/'cp'; calls=[]
    def retry(*a):
        calls.append(1)
        return [] if len(calls)==1 else [S(start=.1,end=.5,text='hello',words=[])]
    args=(folder,None,audio,0,1000,'en',{},1.)
    assert retry_region(*args,retry=retry)==[]
    assert not folder.exists()
    assert retry_region(*args,retry=retry)[0].text=='hello'
    assert retry_region(*args,retry=retry)[0].text=='hello'
    assert len(calls)==2


def test_multiple_short_internal_gaps_and_boundary():
    def w(a,b): return S(start_ms=a,end_ms=b)
    c=Cue(0,3000,'abcdefghijklmno')
    groups={0:[w(900,1100),w(1500,1700),w(2100,2300)]}
    risks=review_rows([c],[(0,3000)],groups,[],{},set())
    assert {r[1] for r in risks}=={'Giữa hai từ','Biên từ'}
    assert not review_rows([c],[(900,1100),(1500,1700),(2100,2300)],groups,[],{},set())
    assert all(r[3] for r in review_rows([c],[(0,3000)],groups,[],{},{0}))


def test_shared_subtract_matches_brute_force():
    from vnvoice.speech_first import subtract_coverage
    import random
    rng=random.Random(1011)
    for _ in range(300):
        spans=[tuple(sorted(rng.sample(range(101),2))) for _ in range(10)]
        covered=[tuple(sorted(rng.sample(range(101),2))) for _ in range(5)]
        points=[i for i in range(100) if any(a<=i<b for a,b in spans) and not any(a<=i<b for a,b in covered)]
        expected=[]
        for i in points:
            if expected and expected[-1][1]==i: expected[-1]=(expected[-1][0],i+1)
            else: expected.append((i,i+1))
        assert subtract_coverage(spans,covered,3)==[(a,b) for a,b in expected if b-a>=3]


def test_empty_primary_remains_retryable(tmp_path,monkeypatch):
    from test_rc551_point_asr import make_wav
    from vnvoice import point_asr, region_asr, model_manager
    src=tmp_path/'src.wav'; make_wav(src,4)
    model=tmp_path/'model.bin'; model.write_bytes(b'fake')
    monkeypatch.setattr(model_manager,'inspect_model',lambda m:{'ready':True,'path':str(model)})
    monkeypatch.setattr(point_asr,'prepare_point_audio',lambda src,dst,a,b,**kw:shutil.copyfile(src,dst) and {'decode':'fixture'})
    monkeypatch.setattr(point_asr,'residual_window',lambda *a:None)
    calls=[]
    class Lazy:
        def __init__(self,*a): pass
        def close(self,**kw): pass
        def transcribe(self,x,**kw):
            calls.append(1)
            return iter([] if len(calls)<=2 else [S(start=.1,end=.5,text='hello',words=[])]),S(language='en')
    monkeypatch.setattr(region_asr,'_LazyRegionModel',Lazy)
    cp=tmp_path/'cache'
    assert not point_asr.recognize_point.__wrapped__(src,0,4000,'en','small',checkpoint_dir=cp)
    assert len(calls)==2
    assert not list(cp.rglob('speech-*.json'))
    assert point_asr.recognize_point.__wrapped__(src,0,4000,'en','small',checkpoint_dir=cp)[0].text=='hello'
    assert len(calls)==3
    assert point_asr.recognize_point.__wrapped__(src,0,4000,'en','small',checkpoint_dir=cp)[0].text=='hello'
    assert len(calls)==3
