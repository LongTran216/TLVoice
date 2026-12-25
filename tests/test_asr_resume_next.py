from types import SimpleNamespace as S
import wave
import threading
import pytest
from vnvoice.chinese_asr import decode_wav
from vnvoice.adaptive_asr import suspicious

def test_sherpa_resumes_after_cancel(tmp_path):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(16000*2*31))
    cancel=threading.Event()
    class Model:
        calls=0
        def create_stream(self): return S(accept_waveform=lambda *a:None,result=S(text='你好'))
        def decode_stream(self,s):
            self.calls+=1
            if self.calls==2: cancel.set()
    m=Model(); cache=tmp_path/'cache'
    with pytest.raises(InterruptedError): decode_wav(p,m,lambda x:[(0,16000)],cancel=cancel,checkpoint=cache)
    cancel.clear()
    out=decode_wav(p,m,lambda x:[(0,16000)],cancel=cancel,checkpoint=cache)
    assert m.calls==3 and [(x.start_ms,x.end_ms) for x in out]==[(0,1000),(30000,31000)]
    assert decode_wav(p,m,lambda x:[],checkpoint=cache)==out and m.calls==3

def test_word_confidence():
    def segment(a,b):
        return S(start=0.,end=1.,text='xin chào',words=[S(start=0.,end=.5,word='xin',probability=a),S(start=.5,end=1.,word=' chào',probability=b)])
    assert suspicious(segment(.2,.3))
    assert not suspicious(segment(.8,.9))
    assert suspicious(S(words=[S(probability=.8),S(probability=.9)]))

def test_gap_checkpoint_entry(tmp_path,monkeypatch):
    import sys
    from vnvoice import subtitle_ai, model_manager, asr_runtime, adaptive_asr, asr_recovery
    source=tmp_path/'source.mp4'; source.write_bytes(b'fake')
    model=tmp_path/'model'; model.mkdir(); (model/'model.bin').write_bytes(b'm')
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a: {'ready':True,'path':str(model)})
    def extract(source,target,cancel=None):
        with wave.open(str(target),'wb') as f:
            f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(64000))
        return {}
    monkeypatch.setattr(asr_runtime,'extract_audio',extract)
    calls=[]
    class Model:
        def __init__(self,*a,**k): pass
        def transcribe(self,*a,**k):
            calls.append('primary')
            return iter([S(start=.1,end=1.,text='八戒',avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.,words=[])]),S(language='zh')
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Model))
    monkeypatch.setattr(adaptive_asr,'retry_segments',lambda model,wav,rows,*args,**kwargs: calls.append('retry') or rows)
    def gap(model,wav,rows,*args,**kw):
        calls.append('gap')
        kw['report'].update(status='checked',deferred=0,unresolved=0,budget_denied=0)
        return rows
    monkeypatch.setattr(asr_recovery,'recover_gaps',gap)
    opts=dict(language='zh',recognition_mode='precise',alignment_mode='fast',checkpoint_dir=tmp_path/'cache')
    first=subtitle_ai.transcribe_video(str(source),**opts)
    assert subtitle_ai.transcribe_video(str(source),**opts)==first
    assert calls==['primary','retry','gap']
    # Legacy retry results must not suppress the new planner; primary stays valid.
    current=next((tmp_path/'cache').rglob('retry-rc727.json'))
    current.rename(current.with_name('retry-rc237.json'))
    subtitle_ai.transcribe_video(str(source),**opts)
    assert calls==['primary','retry','gap','retry','gap']

def test_boundary_subset():
    from vnvoice.subtitle_benchmark import boundary_metrics
    from vnvoice.video_tools import Cue
    ref=[Cue(100,1000,'你好'),Cue(2000,3000,'重复'),Cue(4000,5000,'重复'),Cue(6000,7000,'缺失')]
    pred=[Cue(50,1150,'你好'),Cue(2000,3000,'重复'),Cue(8000,9000,'缺失')]
    result=boundary_metrics(ref,pred)
    assert result['matched']==1 and result['reference_match_rate']==.25
    assert result['onset']['median_signed_ms']==-50 and result['offset']['p90_absolute_ms']==150
    assert boundary_metrics(ref,[])['onset'] is None

def test_digest_changes_with_text():
    from vnvoice.asr_checkpoint import rows_digest
    a=S(start=0,end=1,text='甲'); b=S(start=0,end=1,text='乙')
    assert rows_digest([a],2)!=rows_digest([b],2)
