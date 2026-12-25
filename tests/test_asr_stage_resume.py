from types import SimpleNamespace as S
import wave
import pytest
from vnvoice.asr_checkpoint import checkpoint_path, save_stage, load_stage
from vnvoice.subtitle_quality import asr_review
from vnvoice.video_tools import Cue


def test_checkpoint_roundtrip(tmp_path):
    folder=tmp_path/'cache'
    rows=[S(start=.1,end=1.2,text='八戒',avg_logprob=-.2,no_speech_prob=.1,compression_ratio=1.,words=[S(start=.1,end=1.2,word='八戒',probability=.8)])]
    save_stage(folder,'primary',rows,'zh',2)
    got,lang=load_stage(folder,'primary',2)
    assert lang=='zh' and vars(got[0].words[0])==vars(rows[0].words[0]) and got[0].text=='八戒'
    assert load_stage(folder,'retry',2) is None
    assert load_stage(folder,'primary',.5) is None
    (folder/'primary.json').write_text('{broken')
    assert load_stage(folder,'primary',2) is None


def test_checkpoint_identity(tmp_path):
    wav=tmp_path/'a.wav'; wav.write_bytes(b'1')
    model=tmp_path/'model'; model.mkdir(); (model/'model.bin').write_bytes(b'a')
    key=lambda opts:checkpoint_path(tmp_path,wav,model,opts)
    first=key(['zh']); assert first==key(['zh']) and first!=key(['vi'])
    wav.write_bytes(b'2'); assert first!=key(['zh'])
    second=key(['zh']); (model/'model.bin').write_bytes(b'bb'); assert second!=key(['zh'])


def test_review_preserves_short_dialogue():
    cue=Cue(0,1200,'哥')
    assert any('Một chữ Hán' in x[2] for x in asr_review([cue]))
    assert cue.text=='哥'


def test_multi_segment_recovery(tmp_path):
    from vnvoice.asr_recovery import recover_gaps
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*160000)
    def seg(a,b,text): return S(start=a,end=b,text=text,avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.,words=[])
    class Model:
        calls=0
        def transcribe(self,*a,**k):
            self.calls+=1
            return iter([seg(.1,1.8,'原来是八戒')] if self.calls==1 else [seg(.1,.8,'原来'),seg(.9,1.8,'是八戒')]),None
    out=recover_gaps(Model(),p,[],'zh',10,{'beam_size':4},gate=lambda a:[(0,32000)],fraction=.5)
    assert [s.text for s in out]==['原来','是八戒']


def test_quiet_gain_preserves_time_and_peaks():
    import numpy as np
    from vnvoice.speech_preprocessing import conservative_gain
    x=np.array([-.02,.05,0],dtype=np.float32)
    y=conservative_gain(x)
    assert y.shape==x.shape and np.max(abs(y))<=.201 and np.max(abs(y))>np.max(abs(x))
    assert np.array_equal(conservative_gain(x*10),x*10)
    assert np.array_equal(conservative_gain(x*0),x*0)


def test_resume_actual_entry_point(tmp_path,monkeypatch):
    import sys
    from vnvoice import subtitle_ai, model_manager, asr_runtime, production_runtime
    from vnvoice import adaptive_asr, region_model_cache
    # Keep this lease-reuse test deterministic across CI/container memory limits.
    # Product policy intentionally declines warm caching under measured pressure.
    monkeypatch.setattr(region_model_cache, 'memory_snapshot', lambda: {
        'available': 6 * 1024**3, 'total': 8 * 1024**3, 'rss': 128 * 1024**2
    })
    source=tmp_path/'source.mp4'; source.write_bytes(b'fake')
    model=tmp_path/'model'; model.mkdir(); (model/'model.bin').write_bytes(b'm')
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a: {'ready':True,'path':str(model)})
    monkeypatch.setattr(production_runtime,'release_tts',lambda:None)
    def extract(source,target,cancel=None):
        with wave.open(str(target),'wb') as f:
            f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(64000))
        return {}
    monkeypatch.setattr(asr_runtime,'extract_audio',extract)
    calls=[]
    loads=[]
    class Model:
        def __init__(self,*a,**k): loads.append(1)
        def transcribe(self,*a,**k):
            calls.append('primary')
            return iter([S(start=.1,end=1.,text='八戒',avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.,words=[])]),S(language='zh')
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Model))
    monkeypatch.setattr(adaptive_asr,'retry_segments',lambda model,wav,rows,*args,**kwargs: calls.append('retry') or rows)
    opts=dict(language='zh',recognition_mode='precise',gap_recovery=False,alignment_mode='fast',checkpoint_dir=tmp_path/'cache')
    first=subtitle_ai.transcribe_video(str(source),**opts)
    second=subtitle_ai.transcribe_video(str(source),**opts)
    assert first==second and calls==['primary','retry']
    assert len(loads)==1  # fully cached resume must not load Whisper
    subtitle_ai.transcribe_video(str(source),**(opts|{'checkpoint_dir':None}))
    assert calls==['primary','retry','primary','retry']
    assert len(loads)==1  # fresh decode reuses the already-loaded model
