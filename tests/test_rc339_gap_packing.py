import wave
from types import SimpleNamespace as S
import numpy as np
from vnvoice.gap_batch_asr import batches, recognize_packed, SEPARATOR_MS
from vnvoice import dialogue_recovery as r


def pcm(path,seconds=150):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(np.full(seconds*16000,2000,dtype='<i2').tobytes())
    return path


def segment(a,b,text='好'):
    return S(start=a,end=b,text=text,words=[],avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.)


def test_65_regions_batch_budget_and_native_timecode(tmp_path):
    regions=[(i*2000,i*2000+500) for i in range(65)]
    groups=list(batches(regions)); assert len(groups)==3
    assert all(sum(b-a for a,b in g)+(len(g)-1)*SEPARATOR_MS<=25000 for g in groups)
    class Model:
        calls=0
        def transcribe(self,x,**kw):
            self.calls+=1
            count=(len(x)//16+600)//1100
            return iter([segment(i*1.1+.1,i*1.1+.4) for i in range(count)]),S(language='zh')
    m=Model()
    # Distinct source windows exercise packing independently of exact-content reuse.
    path=tmp_path/'x.wav'; audio=np.full(150*16000,2000,dtype='<i2')
    for i,(a,b) in enumerate(regions): audio[a*16]=2000+i
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(audio.tobytes())
    with wave.open(str(path),'rb') as f:
        cues=recognize_packed(m,f,regions,'zh',dict(beam_size=5,patience=1))
    assert m.calls==3
    assert [(c.start_ms,c.end_ms) for c in cues]==[(a+100,a+400) for a,b in regions]


def test_cross_boundary_rejected_and_retry_packed(tmp_path,monkeypatch):
    from vnvoice import acoustic_intelligence
    monkeypatch.setattr(acoustic_intelligence,'recovery_view',lambda audio:(audio,'gain'))
    class Model:
        calls=0
        def transcribe(self,x,**kw):
            self.calls+=1
            if self.calls==1: return iter([segment(.2,1.4,'跨界'),segment(2.3,2.6,'正确')]),S(language='zh')
            return iter([segment(.1,.4,'一'),segment(1.2,1.5,'二')]),S(language='zh')
    m=Model()
    with wave.open(str(pcm(tmp_path/'x.wav',10)),'rb') as f:
        cues=recognize_packed(m,f,[(1000,1500),(3000,3500),(5000,5500)],'zh',dict(beam_size=5,patience=1))
    assert m.calls==2
    assert [(c.start_ms,c.end_ms,c.text) for c in cues]==[(1100,1400,'一'),(3100,3400,'二'),(5100,5400,'正确')]


def test_worker_bulk_cache_and_single_unchanged(tmp_path,monkeypatch):
    from vnvoice import decoded_audio_cache, model_manager, region_asr
    source=pcm(tmp_path/'x.wav',10); modelpath=tmp_path/'model'; modelpath.mkdir(); (modelpath/'model.bin').write_bytes(b'model')
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw:dst.write_bytes(source.read_bytes()) and {})
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(modelpath)})
    calls=[]
    class Lazy:
        def __init__(self,*a): pass
        def transcribe(self,x,**kw):
            calls.append(len(x)); return iter([segment(.1,.4),segment(1.2,1.5)]),S(language='zh')
        def close(self,retain=False): assert retain
    monkeypatch.setattr(region_asr,'_LazyRegionModel',Lazy)
    for _ in range(2):
        cues=r.recognize_timeline_regions.__wrapped__(source,[(1000,1500),(3000,3500)],'zh','small',checkpoint_dir=tmp_path/'cache',packed=True)
        assert [(c.start_ms,c.end_ms) for c in cues]==[(1100,1400),(3100,3400)]
    assert len(calls)==1
