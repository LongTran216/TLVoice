import wave
import numpy as np
from vnvoice import dialogue_recovery as r
from vnvoice.video_tools import Cue
from vnvoice.deep_gap_recovery import recover_residual
from test_rc356_deep_recall import Model, row, wav

def test_short_gap_plan():
    cues=[Cue(0,1000,'old'),Cue(1150,2000,'next')]
    assert r.gap_review_summary(cues,[(1000,1150)],2000)['windows']==[(1000,1150)]
    assert r.candidate_windows(cues,[(1000,1150)],2000)==[]
    assert list(r.split_ranges([(0,25100)],minimum=100))==[(0,25000),(25000,25100)]

def test_short_vad_context_clipped(tmp_path):
    p=wav(tmp_path/'a.wav'); calls=[]
    def gate(x,t):
        calls.append(len(x)); return [(0,len(x))]
    report=r.scan_gaps_pcm(p,[Cue(0,1000,'old'),Cue(1150,10000,'next')],gate=gate)
    assert report['speech_spans']==[(16000,18400)]
    assert calls==[12000]

def test_short_deep_native_timing(tmp_path):
    p=wav(tmp_path/'a.wav'); m=Model([[row(.61,.73,'啊')]])
    with wave.open(str(p),'rb') as f:
        out=recover_residual(m,f,[(1000,1150)],[],'zh',{'beam_size':3,'patience':1})
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1010,1130,'啊')]
    assert len(m.calls)==1

def test_short_deep_rejects_context(tmp_path):
    p=wav(tmp_path/'a.wav'); m=Model([[row(.3,.73,'旧啊')]])
    with wave.open(str(p),'rb') as f:
        assert not recover_residual(m,f,[(1000,1150)],[],'zh',{'beam_size':3,'patience':1})

def test_short_worker_end_to_end(tmp_path,monkeypatch):
    from vnvoice import decoded_audio_cache, model_manager, region_asr
    p=wav(tmp_path/'a.wav'); mp=tmp_path/'model'; mp.mkdir()
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw: dst.write_bytes(p.read_bytes()) and {})
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(mp)})
    m=Model([[],[],[row(.61,.73,'啊')]])
    # Only the contiguous context call can return the short word. The identical
    # packed alternate may be skipped, so make the stub depend on PCM length.
    from types import SimpleNamespace
    def decode(audio,**kw):
        m.calls.append(len(audio)); return iter([row(.61,.73,'啊')] if len(audio)>3000 else []),SimpleNamespace(language='zh')
    m.transcribe=decode; m.close=lambda retain: None
    monkeypatch.setattr(region_asr,'_LazyRegionModel',lambda *a:m)
    progress=[]
    out=r.recognize_timeline_regions.__wrapped__(p,[(1000,1150)],'zh','small',packed=True,deep=True,progress=lambda a,b,c:progress.append(a/b))
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1010,1130,'啊')]
    assert progress==sorted(progress) and progress[-1]==1
    assert r.plan_insertions([Cue(0,1000,'old'),Cue(1150,2000,'next')],out,set(),10000)==(set(),list(out))
